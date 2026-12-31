let[@inline never] f x = (x lsr 63) mod 2
let[@inline never] g x = x lsr 63
let () = Printf.printf "%d %d\n" (f 0) (g 0)
