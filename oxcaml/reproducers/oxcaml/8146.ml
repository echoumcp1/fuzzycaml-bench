let[@inline never] eq (x : 'a) (y : 'a) = x = y
let[@inline never] lt (x : 'a) (y : 'a) = x < y
let[@inline never] le (x : 'a) (y : 'a) = x <= y
let[@inline never] ge (x : 'a) (y : 'a) = x >= y

let () =
  let nan = Sys.opaque_identity (Stdlib_stable.Float32.of_float Float.nan) in
  let one = Sys.opaque_identity (Stdlib_stable.Float32.of_float 1.) in
  Printf.printf "%b %b %b %b\n" (eq nan nan) (lt nan one) (le nan one) (ge nan nan)
