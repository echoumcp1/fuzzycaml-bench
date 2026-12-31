let () =
  match float_of_string_opt "0x1.1p1_0" with
  | None -> print_endline "None"
  | Some x -> Printf.printf "%h\n" x
