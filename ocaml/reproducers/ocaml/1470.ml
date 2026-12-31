external opaque : 'a -> 'a = "%opaque"
let compare_nan () =
  not (opaque nan < 0.0)
[@@inline never]

let x = print_endline (string_of_bool (compare_nan ()))
