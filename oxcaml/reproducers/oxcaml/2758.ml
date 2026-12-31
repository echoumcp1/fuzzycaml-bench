external of_int64 : (int64[@local_opt]) -> (float32[@local_opt])
  = "caml_float32_of_int64_bytecode" "caml_float32_of_int64"
  [@@noalloc] [@@unboxed] [@@builtin]
external to_float : (float32[@local_opt]) -> (float[@local_opt]) = "%floatoffloat32"

(* More values are live than there are registers, so that some conversions read their operand from the stack. *)
let[@inline never] f x =
  let a0 = Int64.mul x 3L in
  let a1 = Int64.mul x 4L in
  let a2 = Int64.mul x 5L in
  let a3 = Int64.mul x 6L in
  let a4 = Int64.mul x 7L in
  let a5 = Int64.mul x 8L in
  let a6 = Int64.mul x 9L in
  let a7 = Int64.mul x 10L in
  let a8 = Int64.mul x 11L in
  let a9 = Int64.mul x 12L in
  let a10 = Int64.mul x 13L in
  let a11 = Int64.mul x 14L in
  let a12 = Int64.mul x 15L in
  let a13 = Int64.mul x 16L in
  let a14 = Int64.mul x 17L in
  let a15 = Int64.mul x 18L in
  let f0 = of_int64 a0 in
  let f1 = of_int64 a1 in
  let f2 = of_int64 a2 in
  let f3 = of_int64 a3 in
  let f4 = of_int64 a4 in
  let f5 = of_int64 a5 in
  let f6 = of_int64 a6 in
  let f7 = of_int64 a7 in
  let f8 = of_int64 a8 in
  let f9 = of_int64 a9 in
  let f10 = of_int64 a10 in
  let f11 = of_int64 a11 in
  let f12 = of_int64 a12 in
  let f13 = of_int64 a13 in
  let f14 = of_int64 a14 in
  let f15 = of_int64 a15 in
  let s = Int64.logxor a0 ( Int64.logxor a1 ( Int64.logxor a2 ( Int64.logxor a3 ( Int64.logxor a4 ( Int64.logxor a5 ( Int64.logxor a6 ( Int64.logxor a7 ( Int64.logxor a8 ( Int64.logxor a9 ( Int64.logxor a10 ( Int64.logxor a11 ( Int64.logxor a12 ( Int64.logxor a13 ( Int64.logxor a14 ( a15))))))))))))))) in
  Printf.printf "%Ld\n" s;
  Printf.printf "%g\n" (to_float f0);
  Printf.printf "%g\n" (to_float f1);
  Printf.printf "%g\n" (to_float f2);
  Printf.printf "%g\n" (to_float f3);
  Printf.printf "%g\n" (to_float f4);
  Printf.printf "%g\n" (to_float f5);
  Printf.printf "%g\n" (to_float f6);
  Printf.printf "%g\n" (to_float f7);
  Printf.printf "%g\n" (to_float f8);
  Printf.printf "%g\n" (to_float f9);
  Printf.printf "%g\n" (to_float f10);
  Printf.printf "%g\n" (to_float f11);
  Printf.printf "%g\n" (to_float f12);
  Printf.printf "%g\n" (to_float f13);
  Printf.printf "%g\n" (to_float f14);
  Printf.printf "%g\n" (to_float f15);
  ()

let () = f 0x7_0000_0001L
