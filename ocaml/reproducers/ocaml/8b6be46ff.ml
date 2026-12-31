let[@inline never] f n = 1 mod n
let[@inline never] g n = -1 mod n
let () = Printf.printf "%d %d %d\n" (f 1) (f 2) (g 1)
