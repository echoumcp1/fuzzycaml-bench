let rec f x = g x and g x = f x
let h x = x
let test s a b =
  print_endline (s ^ ": " ^ (match compare a b with
    | n -> string_of_int n
    | exception Invalid_argument m -> m))
let () =
  test "f g" f g; test "g f" g f; test "f h" f h; test "g h" (Sys.opaque_identity g) h; test "h g" h g
