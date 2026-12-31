(* FLAGS -extension layout_poly_alpha -extension layouts_beta *)
external to_float : float# -> float = "%box_float"

let a, b =
  let poly_ f x = let module M = struct let y = x end in M.y in
  f 1, to_float (f #2.5)

let () = Printf.printf "%d %g\n" a b
