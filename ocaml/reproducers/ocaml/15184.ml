let[@warning "-redundant-case"] test g x =
  match x with _ -> 1 | (0 | 1) when g () -> 5

let () = Printf.printf "%d\n" (test (fun () -> true) 0)
