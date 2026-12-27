(* FLAGS -Oclassic *)
let f y =
  let r = ref 0 in
  r := y;
  try y mod 0 with Not_found -> !r
let () = print_endline (match f 3 with _ -> "none" | exception Division_by_zero -> "div")
