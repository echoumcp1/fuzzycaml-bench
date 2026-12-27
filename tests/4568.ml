let o = Sys.opaque_identity
external blit : string list array -> int -> string list array -> int -> int -> unit = "%arrayblit"
let[@inline never] f (old : string list array) k i =
  let young = o [ i; i + 1; i + 2 ] in
  let item = o [ string_of_int i ] in
  let src = Array.make 200 item in
  for j = 0 to 200 do blit src 0 old ((k + (j * 200)) land 65535) 200 done;
  let more = o (i, [ i ]) in
  List.fold_left ( + ) 0 young + List.length (snd more) + String.length (List.hd item)
let () =
  let old = Array.make 66000 [] in
  Gc.full_major ();
  let s = ref 0 in
  for i = 1 to 2_000 do s := !s + f old (i * 200) i; Array.fill old 0 66000 [] done;
  Printf.printf "%d\n" !s
