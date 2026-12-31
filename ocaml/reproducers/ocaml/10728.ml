let[@inline always] f () () = print_endline "4"
let () = (let () = print_string "3" in f) (print_string "2") (print_string "1")

let[@inline never] f () () = print_endline "4"
let () = (let () = print_string "3" in f) (print_string "2") (print_string "1")

let[@inline never] g x =
  (let () = print_string "3" in fun () () -> print_endline x) (print_string "2") (print_string "1")
let () = g "4"
