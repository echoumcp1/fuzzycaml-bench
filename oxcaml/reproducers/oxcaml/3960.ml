external get64 : bytes -> int -> int64 = "%caml_bytes_get64u"
let[@inline never] set_then_get b i =
  Bytes.unsafe_set b i 'y';
  Int64.add (get64 b i) 1L
let () =
  let bad = ref 0 in
  for _ = 1 to 5_000_000 do
    let b = Bytes.make 8 'a' in
    if not (Int64.equal (set_then_get b (Sys.opaque_identity 0)) 0x616161616161617aL) then incr bad;
    if Bytes.get (Sys.opaque_identity b) 0 <> 'y' then incr bad
  done;
  Printf.printf "%s\n" (if !bad = 0 then "ok" else "wrong")
