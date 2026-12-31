(* MPR#7680 *)
let f () =
  let (a, b) =
    try (1, 2)
    with _ -> assert false
  in
  if a + b = 3 then raise Not_found

let () = try f (); print_endline "returned" with Not_found -> print_endline "Not_found"
