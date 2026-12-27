(* count_exprs.exe IN.ml OUT.ml: copies a program and adds counters. When OUT ends, it writes four
   numbers to the file "counts": all expressions, the ones that ran, all named parameters, and the
   ones whose value was used.

   We did not use bisect_ppx because it does not show whether a function used the value of a
   parameter, and it only counts branch coverage (roughly). This tool counts expression coverage
   and which parameters a function used. *)
open Parsetree

(* A region is code that runs as a whole or not at all, such as one branch of an [if]. *)
type region =
  { hits : int
  ; mutable expressions : int
  }

let counters = ref 0

let new_counter () =
  let counter = !counters in
  incr counters;
  counter
;;

let new_region () = { hits = new_counter (); expressions = 0 }
let top_level = new_region ()
let regions = ref [ top_level ]
let current = ref top_level

(* The parameters in scope, with the counter of their uses. *)
let params = ref []
let param_counters = ref []

let count counter =
  let open Ast_helper.Exp in
  let hit = ident (Location.mknoloc (Longident.Ldot (Lident "Counts__", "hit"))) in
  apply hit [ Nolabel, constant (Pconst_integer (string_of_int counter, None)) ]
;;

let in_region map x =
  let region = new_region () in
  let outer = !current in
  regions := region :: !regions;
  current := region;
  let mapped = map x in
  current := outer;
  region, mapped
;;

let rec variable pattern =
  match pattern.ppat_desc with
  | Ppat_var name -> Some name.txt
  | Ppat_constraint (pattern, _) | Ppat_alias (pattern, _) -> variable pattern
  | _ -> None
;;

let mapper =
  let open Ast_mapper in
  let expr mapper e =
    !current.expressions <- !current.expressions + 1;
    let expr = mapper.expr mapper in
    let branch e =
      let region, e = in_region expr e in
      Ast_helper.Exp.sequence (count region.hits) e
    in
    let case c =
      { c with pc_guard = Option.map expr c.pc_guard; pc_rhs = branch c.pc_rhs }
    in
    let cases = List.map case in
    let desc =
      match e.pexp_desc with
      | Pexp_ident { txt = Lident name; _ } when List.mem_assoc name !params ->
        Pexp_sequence (count (List.assoc name !params), e)
      | Pexp_ifthenelse (condition, yes, no) ->
        let condition = expr condition in
        let yes = branch yes in
        Pexp_ifthenelse (condition, yes, Option.map branch no)
      | Pexp_match (scrutinee, arms) ->
        let scrutinee = expr scrutinee in
        Pexp_match (scrutinee, cases arms)
      | Pexp_try (body, handlers) ->
        let body = expr body in
        Pexp_try (body, cases handlers)
      | Pexp_function (function_params, constraint_, body) ->
        let outer = !params in
        let param p =
          match p.pparam_desc with
          | Pparam_val (label, default, pattern) ->
            let default = Option.map expr default in
            Option.iter
              (fun name ->
                 let uses = new_counter () in
                 param_counters := uses :: !param_counters;
                 params := (name, uses) :: !params)
              (variable pattern);
            { p with pparam_desc = Pparam_val (label, default, pattern) }
          | Pparam_newtype _ -> p
        in
        let function_params = List.map param function_params in
        let body =
          match body with
          | Pfunction_body body -> Pfunction_body (branch body)
          | Pfunction_cases (arms, loc, attributes) ->
            Pfunction_cases (cases arms, loc, attributes)
        in
        params := outer;
        Pexp_function (function_params, constraint_, body)
      (* The code after a definition does not run if the definition raises. *)
      | Pexp_let (recursive, bindings, body) ->
        let bindings = List.map (mapper.value_binding mapper) bindings in
        Pexp_let (recursive, bindings, branch body)
      | Pexp_sequence (first, second) ->
        let first = expr first in
        Pexp_sequence (first, branch second)
      | Pexp_lazy body -> Pexp_lazy (branch body)
      | Pexp_for (index, first, last, direction, body) ->
        let first = expr first in
        let last = expr last in
        Pexp_for (index, first, last, direction, branch body)
      | Pexp_while (condition, body) ->
        let condition = expr condition in
        Pexp_while (condition, branch body)
      | _ -> (default_mapper.expr mapper e).pexp_desc
    in
    { e with pexp_desc = desc }
  in
  let class_field mapper field =
    match field.pcf_desc with
    | Pcf_method
        ( name
        , privacy
        , Cfk_concrete (override, ({ pexp_desc = Pexp_poly (body, ty); _ } as poly)) ) ->
      let region, body = in_region (mapper.expr mapper) body in
      let body = Ast_helper.Exp.sequence (count region.hits) body in
      let poly = { poly with pexp_desc = Pexp_poly (body, ty) } in
      { field with pcf_desc = Pcf_method (name, privacy, Cfk_concrete (override, poly)) }
    | _ -> default_mapper.class_field mapper field
  in
  let module_expr mapper m =
    match m.pmod_desc with
    | Pmod_functor (param, ({ pmod_desc = Pmod_structure items; _ } as body)) ->
      let region, items = in_region (mapper.structure mapper) items in
      let items = Ast_helper.Str.eval (count region.hits) :: items in
      { m with
        pmod_desc = Pmod_functor (param, { body with pmod_desc = Pmod_structure items })
      }
    | _ -> default_mapper.module_expr mapper m
  in
  { default_mapper with expr; class_field; module_expr; attribute = (fun _ a -> a) }
;;

(* FuzzyCaml names its top-level values v0, v1 and so on. The helpers before the first one are the
   same in all programs and do not count. *)
let is_generated item =
  match item.pstr_desc with
  | Pstr_value (_, { pvb_pat; _ } :: _) ->
    (match variable pvb_pat with
     | Some name ->
       String.length name > 1 && name.[0] = 'v' && name.[1] >= '0' && name.[1] <= '9'
     | None -> false)
  | _ -> false
;;

let rec add_counters = function
  | item :: _ as items when is_generated item ->
    List.map (mapper.structure_item mapper) items
  | item :: rest -> item :: add_counters rest
  | [] -> []
;;

let counts_module () =
  let ints numbers = String.concat ";" (List.map string_of_int numbers) in
  Printf.sprintf
    "module Counts__ = struct\n\
    \  let hits = Array.make %d 0\n\
    \  let hit counter = hits.(counter) <- hits.(counter) + 1\n\
    \  let () = hit %d\n\
    \  let regions = [%s]\n\
    \  let params = [%s]\n\
    \  let sum = List.fold_left (fun total (counter, n) -> if hits.(counter) > 0 then \
     total + n else total) 0\n\
    \  let () = at_exit (fun () ->\n\
    \    let out = open_out \"counts\" in\n\
    \    Printf.fprintf out \"%%d %%d %%d %%d\\n\" (List.fold_left (fun total (_, n) -> \
     total + n) 0 regions) (sum regions)\n\
    \      (List.length params) (sum (List.map (fun counter -> counter, 1) params));\n\
    \    close_out out)\n\
     end\n"
    !counters
    top_level.hits
    (String.concat
       ";"
       (List.map (fun r -> Printf.sprintf "%d, %d" r.hits r.expressions) !regions))
    (ints !param_counters)
;;

let () =
  let source = In_channel.with_open_bin Sys.argv.(1) In_channel.input_all in
  let program = add_counters (Parse.implementation (Lexing.from_string source)) in
  Out_channel.with_open_bin Sys.argv.(2) (fun out ->
    output_string out (counts_module ());
    let formatter = Format.formatter_of_out_channel out in
    Pprintast.structure formatter program;
    Format.pp_print_newline formatter ())
;;
