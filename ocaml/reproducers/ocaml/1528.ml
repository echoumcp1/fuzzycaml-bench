let () =
  List.iter (fun s -> Printf.printf "%s: %s\n" s (match float_of_string_opt s with None -> "None" | Some x -> Printf.sprintf "%h" x))
    [ "0x1p10"; "0x1p99999999999999999999"; "0x1p-99999999999999999999"; "0x0p99999999999999999999" ]
