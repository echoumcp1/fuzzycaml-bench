(* FLAGS -extension simd *)
external get : bytes -> int -> int32x4# = "%caml_bytes_getu128u#"
external set : bytes -> int -> int32x4# -> unit = "%caml_bytes_setu128u#"
let[@inline never] f b i j = set b (j - 20) (get b (i - 16))
let[@inline never] g b = set b 5008 (get b 5104)
let () =
  let b = Bytes.init 6000 (fun i -> Char.chr (i land 127)) in
  f b 100 200; g b;
  print_int (Char.code (Bytes.get b 180)); print_int (Char.code (Bytes.get b 5008))
