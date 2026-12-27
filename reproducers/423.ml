exception E of { mutable a : int; mutable b : string; c : int }
type t = ..
type t += R of { mutable x : int; mutable y : int }
let[@inline never] f = function
  | E r -> r.a <- r.a + 1; r.b <- r.b ^ "!"; Printf.printf "%d %s %d\n" r.a r.b r.c
  | _ -> print_endline "other"
let[@inline never] g = function R r -> r.x <- r.y + 10; r.y <- 7; r.x + r.y + (r.x * 100) | _ -> 0
let () = f (E { a = 1; b = "b"; c = 3 }); print_int (g (R { x = 1; y = 2 }))
