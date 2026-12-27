external set32 : bytes -> int -> int32 -> unit = "%caml_string_set32"
external set64 : bytes -> int -> int64 -> unit = "%caml_string_set64"
let[@inline never] f b x y = set32 b 0 x; set64 b 4 y
let () =
  let b = Bytes.make 12 '-' in
  f b 0x64636261l 0x6c6b6a6968676665L;
  print_endline (Bytes.to_string b)
