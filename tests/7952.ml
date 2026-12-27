(* FLAGS -flambda2-reaper *)
let[@inline never] f x =
  let go b = b [@@inline never] [@@local never] in
  let rec loop n acc = if n <= 0 then acc else (ignore (Float.sign_bit acc); loop (n - 1) acc) in
  ignore (go (if x then 3.0 else loop 0 (Float.sqrt 2.0)));
  print_string "x"
let () = f false; print_string "y"
