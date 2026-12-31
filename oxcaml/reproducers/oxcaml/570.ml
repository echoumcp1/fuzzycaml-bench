let[@inline never][@local never] f n =
  let n = Int64.of_int n in
  Int64.to_int (Int64.add n (Int64.of_int Int.min_int))

let () = Printf.printf "0x%x\n" (f 1)
