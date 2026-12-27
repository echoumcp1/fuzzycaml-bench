(* FLAGS -O3 -flambda2-match-in-match *)
(* F never returns for this argument, so no environment is left to join. *)
exception Fail of string
module [@inline never] F (X : sig val b : bool end) = struct
  let v = if X.b then raise (Fail "k") else "x"
end
module B = struct let b = true end
let () =
  match
    let module M = F (B) in
    M.v
  with
  | s -> print_endline s
  | exception Fail s -> print_endline ("Fail " ^ s)
