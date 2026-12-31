(* The function part of a partial application is evaluated once, before the calls. *)
let[@inline never] g x = print_endline "g"; x

let () =
  let f = (let r = g 1 in fun a b -> a + b + r) 2 in
  Printf.printf "%d\n" (f 3);
  Printf.printf "%d\n" (f 4)
