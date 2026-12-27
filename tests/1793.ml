external box_f : float# -> float = "%box_float"
external unbox_f : float -> float# = "%unbox_float"
let ( let+ ) (x, y) f = f (x, y)
let ( and+ ) (x : string) (y : float#) = x, box_f y
let[@inline never] k x y = let+ a = x and+ b = unbox_f y in Printf.sprintf "%s %g" a b
let () = print_endline (k "s" (Sys.opaque_identity 2.5))
