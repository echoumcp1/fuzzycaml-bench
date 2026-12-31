(* From the test of the fix: D is a rebinding of A. *)
type t = ..
type t += A | B
type t += C
type t += D = A

let f x y = match x, y with
  | B, C -> 'x'
  | (A | B), A -> 'a'
  | (A | B), B -> 'b'
  | (C | D), (A | B | C) -> 'c'
  | _, _ -> '_'

let g x y = match x, y with
  | Some B, C -> 'x'
  | (Some A | Some B), A -> 'a'
  | (Some A | Some B), B -> 'b'
  | (Some C | Some D), (A | B | C) -> 'c'
  | _, _ -> '_'

let () =
  let all = [ A; B; C; D ] in
  List.iter (fun x -> List.iter (fun y -> print_char (f x y)) all) all;
  print_newline ();
  List.iter (fun x -> List.iter (fun y -> print_char (g (Some x) y)) all) all;
  print_newline ()
