let o = Sys.opaque_identity
let[@inline never] f = function 1. | 2. -> "a" | 1.0 | 3. -> "b" | _ -> "c"
let[@inline never] g x y = match x, y with
  | 1., 0 -> "a" | 1.0, 1 -> "b" | 0x1p0, _ -> "c" | 2., _ -> "d" | _ -> "e"
let[@inline never] h x y = match x, y with
  | 1., true -> 1 | 2., false -> 2 | 1.0, false -> 3 | 2.0, true -> 4 | _ -> 5
let () =
  List.iter (fun x -> print_string (f x)) [ 1.; 2.; 3.; 4. ];
  List.iter (fun x -> List.iter (fun y -> print_string (g x y)) [ 0; 1; 2 ]) [ 1.; 2.; o 3. ];
  List.iter (fun x -> List.iter (fun y -> print_int (h x y)) [ true; false ]) [ 1.; 2.; 3. ];
  print_newline ()
