let[@inline never] f a =
  let x0 = Nativeint.of_int (Array.unsafe_get a 0) in
  let x1 = Nativeint.of_int (Array.unsafe_get a 1) in
  let x2 = Nativeint.of_int (Array.unsafe_get a 2) in
  let x3 = Nativeint.of_int (Array.unsafe_get a 3) in
  let x4 = Nativeint.of_int (Array.unsafe_get a 4) in
  let x5 = Nativeint.of_int (Array.unsafe_get a 5) in
  let x6 = Nativeint.of_int (Array.unsafe_get a 6) in
  let k = Array.unsafe_get a 0 land 7 in
  let m0 = Nativeint.mul x5 1003n in
  let m1 = Nativeint.mul x2 1005n in
  let m2 = Nativeint.mul x1 1007n in
  let m3 = Nativeint.mul x3 1009n in
  let s0 = Nativeint.shift_right x3 k in
  let x2 = s0 in
    Nativeint.add (Nativeint.add (Nativeint.add (Nativeint.add (Nativeint.add (Nativeint.add
    (Nativeint.logxor (Nativeint.logxor (Nativeint.add (Nativeint.add (Nativeint.add
    (Nativeint.add (Nativeint.logxor (Nativeint.add (Nativeint.logxor (Nativeint.logxor
    (Nativeint.add (Nativeint.add (Nativeint.add (s0) x0) x1) x2) x3) x4) x5) x6) x0) x1) x2)
    x3) x4) x5) x6) m0) m1) m2) m3) (Nativeint.of_int k)

let () = Printf.printf "%nd\n" (f (Array.init 7 (fun i -> i + 1)))
