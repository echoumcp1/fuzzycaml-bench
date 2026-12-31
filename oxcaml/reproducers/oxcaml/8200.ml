(* FLAGS -g -O3 -cfg-merge-blocks *)
(* FLAGS -g -cfg-merge-blocks *)
let[@inline never] two_raises b exn =
  if b then
    raise exn
  else
    raise exn
let () =
  Printexc.record_backtrace true;
  List.iter (fun b ->
    (try ignore (two_raises b Not_found) with _ -> print_string (Printexc.get_backtrace ())))
    [ true; false ]
