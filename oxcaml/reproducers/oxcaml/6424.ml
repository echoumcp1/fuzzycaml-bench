let[@inline never] shift_then_mul (x : int64) =
  Int64.mul (Int64.shift_left x 63) 3L

let[@inline never] mul_then_shift (x : int64) =
  Int64.shift_left (Int64.mul x 3L) 63

let () =
  Printf.printf "%Ld\n" (shift_then_mul 1L);
  Printf.printf "%Ld\n" (mul_then_shift 1L)
