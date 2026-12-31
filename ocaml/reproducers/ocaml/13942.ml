(* FLAGS -runtime-variant d *)
(* FLAGS BYTECODE -runtime-variant d *)
let get = Sys.opaque_identity Float.Array.get
let () =
  match get (Sys.opaque_identity (Float.Array.create 0)) 0 with
  | _ -> print_string "no exception"
  | exception Invalid_argument _ -> print_string "ok"
