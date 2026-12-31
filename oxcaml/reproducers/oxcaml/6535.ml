external int8_u_of_int : int -> int8# = "%int8#_of_int"
external char_u_of_int8_u : int8# -> char# = "%identity"

let[@inline never] f = function
  | #'\x00' -> 0
  | #'\xf0' -> 1
  | #'\xff' -> 2
  | _ -> 3

let () = Printf.printf "%d\n" (f (char_u_of_int8_u (int8_u_of_int (Sys.opaque_identity 0xff))))
