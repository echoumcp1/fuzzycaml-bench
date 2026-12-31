(* FLAGS -O3 -flambda2-match-in-match *)
(* The result types of F say that it returns only when b is false. *)
exception Fail of string
module [@inline never] F (X : sig val b : bool end) = struct
  let v = if X.b then raise (Fail "k") else "x"
end
let[@inline never] run b =
  let r =
    match
      let module M = F (struct let b = b end) in
      M.v
    with
    | s -> s
    | exception Fail s -> if b then "raised " ^ s else "impossible"
  in
  r ^ if b then " true" else " false"
let () = print_endline (run true); print_endline (run false)
