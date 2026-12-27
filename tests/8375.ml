(* FLAGS -O2 -dflambda-heavy-invariants *)
(* FILE m1.ml *)
let rec find = function
  | [] -> None
  | x :: l -> if x = 1 then Some x else find l

let v = find []
(* FILE prog.ml *)
let () = print_string (match M1.v with None -> "None" | Some _ -> "Some")
