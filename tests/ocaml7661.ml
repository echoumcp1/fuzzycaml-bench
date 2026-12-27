type t = ..
type t += A | X of int
type t += B = A | Y = X
let[@inline never] f x y =
  match x, y with
  | A, false -> 1
  | B, true -> 2
  | _, false -> 3
  | A, true -> 4
  | _ -> 5
let[@inline never] g x y =
  match x, y with
  | X 0, 0 -> "x0"
  | Y n, 1 -> "y" ^ string_of_int n
  | X n, _ -> "x" ^ string_of_int n
  | _ -> "other"
let () =
  List.iter (fun x -> List.iter (fun y -> print_int (f x y)) [ false; true ]) [ A; B; X 0 ];
  List.iter (fun x -> List.iter (fun y -> print_string (g x y)) [ 0; 1; 2 ]) [ X 0; Y 3; A ]
