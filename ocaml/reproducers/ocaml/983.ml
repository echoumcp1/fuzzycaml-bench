type t = { x : int; y : int }
let f x = { x; y = x / 0 }.x
let () =
  print_endline
    (try ignore (f 1); "no exception" with Division_by_zero -> "Division_by_zero")
