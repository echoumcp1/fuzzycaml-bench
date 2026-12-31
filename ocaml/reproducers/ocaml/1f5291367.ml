let[@inline never] f n =
  let high = ref n and count = ref 0 in
  for _ = 1 to !high do
    incr count;
    if !high < 6 then incr high
  done;
  !count

let () = Printf.printf "%d\n" (f 3)
