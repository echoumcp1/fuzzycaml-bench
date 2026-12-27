open Stdlib_stable
let show x = Printf.printf "%.1f\n" (Float32.to_float x)
let () = show 9007199791611905.s; show 36028799166447617.s
let () = show (Float32.of_int 9007199791611905); show (Float32.of_int 36028799166447617)
let () = show (Float32.of_int (Sys.opaque_identity 36028799166447617))
