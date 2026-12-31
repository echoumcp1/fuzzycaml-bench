(* FILE a.ml *)
let _unused _ = try () with _ -> ()

let[@inline always] trigger_bug x =
  let ok =
    match x with
    | None
    | Some "" -> true
    | Some _ -> false
  in
  if x = Some "" && not ok then failwith "impossible"
(* FILE b.ml *)
let bug x = A.trigger_bug x
(* FILE prog.ml *)
let () =
  B.bug (Some "");
  print_endline "ok"
