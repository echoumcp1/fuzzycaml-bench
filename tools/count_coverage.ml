(* count_coverage.exe IN.ml OUT.ml: copies a program and adds counters. When OUT ends, it writes the
   file "counts". The first line has four numbers: all expressions, the ones that ran, all named
   parameters, and the ones whose value was used. Then comes one line for each decision.

   A decision is the condition of an [if], a [while] or a [when], or any other expression with [&&]
   or [||]. Its conditions are the operands of [&&], [||] and [not]. The line of a decision has the
   number of its conditions and then its different evaluations, with the value of the decision as
   the last letter. For example, [a || b] gives "2 FTT T-T" if [a] was false and [b] true, and
   later [a] was true and [b] did not run. MC/DC can be computed from these lines too, because the
   values of one evaluation stay together.

   We did not use bisect_ppx because it does not show whether a function used the value of a
   parameter, and it only counts branch coverage (roughly). *)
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

(* The number of conditions of each decision, by the number of the decision. *)
let conditions_of = Hashtbl.create 100

let call name arguments =
  let path = Option.get (Longident.unflatten [ "Counts__"; name ]) in
  Ast_helper.Exp.(
    apply (ident (Location.mknoloc path)) (List.map (fun e -> Asttypes.Nolabel, e) arguments))
;;

let int n = Ast_helper.(Exp.constant (Const.int n))
let count counter = call "hit" [ int counter ]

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

let is_ident names e =
  match e.pexp_desc with
  | Pexp_ident { txt = Lident name; _ } -> List.mem name names
  | _ -> false
;;

(* Records the values of the conditions of [e] and of [e] itself. They are in a local variable,
   because a condition can call a function that evaluates the same decision again. An evaluation
   that raises is not recorded. *)
let decision expr e =
  let id = Hashtbl.length conditions_of in
  Hashtbl.replace conditions_of id 0;
  let conditions = ref 0 in
  let values = Ast_helper.Exp.ident (Location.mknoloc (Longident.Lident "values__")) in
  let rec operands e =
    match e.pexp_desc with
    | Pexp_apply (operator, (([ _; _ ] | [ _ ]) as arguments))
      when is_ident
             (if List.length arguments = 2 then [ "&&"; "||" ] else [ "not" ])
             operator ->
      !current.expressions <- !current.expressions + 1;
      let operator = expr operator in
      let arguments = List.map (fun (label, e) -> label, operands e) arguments in
      { e with pexp_desc = Pexp_apply (operator, arguments) }
    | _ ->
      let condition = !conditions in
      incr conditions;
      call "condition" [ values; int condition; expr e ]
  in
  let e = operands e in
  Hashtbl.replace conditions_of id !conditions;
  let open Ast_helper in
  Exp.let_
    Nonrecursive
    [ Vb.mk (Pat.var (Location.mknoloc "values__")) (call "start" [ int !conditions ]) ]
    (call "decision" [ int id; values; e ])
;;

let mapper =
  let open Ast_mapper in
  let count_expr mapper e =
    !current.expressions <- !current.expressions + 1;
    let expr = mapper.expr mapper in
    let decision = decision expr in
    let branch e =
      let region, e = in_region expr e in
      Ast_helper.Exp.sequence (count region.hits) e
    in
    let case c =
      { c with pc_guard = Option.map decision c.pc_guard; pc_rhs = branch c.pc_rhs }
    in
    let cases = List.map case in
    let desc =
      match e.pexp_desc with
      | Pexp_ident { txt = Lident name; _ } when List.mem_assoc name !params ->
        Pexp_sequence (count (List.assoc name !params), e)
      | Pexp_ifthenelse (condition, yes, no) ->
        let condition = decision condition in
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
        let constraint_, body =
          match constraint_, body with
          (* Pprintast forgets the parentheses in [fun x : (int -> bool) -> body]. *)
          | Some (Pconstraint ty), Pfunction_body body ->
            None, Pfunction_body (Ast_helper.Exp.constraint_ (branch body) ty)
          | _, Pfunction_body body -> constraint_, Pfunction_body (branch body)
          | _, Pfunction_cases (arms, loc, attributes) ->
            constraint_, Pfunction_cases (cases arms, loc, attributes)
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
        let condition = decision condition in
        Pexp_while (condition, branch body)
      | _ -> (default_mapper.expr mapper e).pexp_desc
    in
    { e with pexp_desc = desc }
  in
  let expr mapper e =
    match e.pexp_desc with
    | Pexp_apply (operator, [ _; _ ]) when is_ident [ "&&"; "||" ] operator ->
      decision (mapper.expr mapper) e
    | _ -> count_expr mapper e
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
    \  let evaluations = Array.make %d []\n\
    \  let start conditions = Bytes.make (conditions + 1) '-'\n\
    \  let condition values i b = Bytes.set values i (if b then 'T' else 'F'); b\n\
    \  let decision id values b =\n\
    \    ignore (condition values (Bytes.length values - 1) b);\n\
    \    let values = Bytes.to_string values in\n\
    \    if not (List.mem values evaluations.(id)) then evaluations.(id) <- values :: \
     evaluations.(id);\n\
    \    b\n\
    \  let conditions = [|%s|]\n\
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
    \    Array.iteri (fun id seen -> Printf.fprintf out \"%%d %%s\\n\" conditions.(id) \
     (String.concat \" \" seen)) evaluations;\n\
    \    close_out out)\n\
     end\n"
    !counters
    (Hashtbl.length conditions_of)
    (ints (List.init (Hashtbl.length conditions_of) (Hashtbl.find conditions_of)))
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
