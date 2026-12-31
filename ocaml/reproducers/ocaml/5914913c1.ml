let[@inline never] f (a : int array) i = a.(i) <- (print_endline "value"; 1)
let () = try f [| 0 |] 3 with Invalid_argument _ -> print_endline "out of bounds"
