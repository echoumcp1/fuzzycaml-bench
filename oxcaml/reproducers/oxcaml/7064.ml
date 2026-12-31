(* FLAGS BYTECODE *)
external of_int64 : int64 -> float32 = "%float32_of_int64"
external of_nativeint : nativeint -> float32 = "%float32_of_nativeint"
external to_float : float32 -> float = "%floatoffloat32"

(* One above the midpoint between two adjacent float32 values at 2^54. *)
let input = Sys.opaque_identity (Int64.add (Int64.add (Int64.shift_left 1L 54) (Int64.shift_left 1L 30)) 1L)

let () =
  Printf.printf "%h\n" (to_float (of_int64 input));
  Printf.printf "%h\n" (to_float (of_nativeint (Int64.to_nativeint input)))
