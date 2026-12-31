let[@inline never] f (r : int option ref) =
  match r with
  | ({ contents = Some (1 as x) } | { contents = Some x }) when (r := None; false) -> x
  | { contents = None } -> 0
  | { contents = Some v } -> v + 1000

let () =
  match f (ref (Some 2)) with
  | n -> Printf.printf "%d\n" n
  | exception Match_failure _ -> print_endline "Match_failure"
