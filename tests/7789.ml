let f () =
  let k x = if Some 0 = Some (Sys.opaque_identity 0) then Char.code (Char.chr x) else 0 in
  let r = ref 0 in k !r
let () = print_int (f ())
