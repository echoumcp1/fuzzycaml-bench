let o = Sys.opaque_identity
let[@inline never] f = function [| x; y |] -> x +. y | [| x |] -> x | _ -> 0.
let[@inline never] g a = match a with [| 1.5; x |] -> x | [| x; _ |] -> -.x | _ -> 0.
let[@inline never] h a = match a with [| x; _ |] -> Some x | _ -> None
let () =
  Printf.printf "%g %g %g %g\n" (f (o [| 1.5; 2.5 |])) (f (o [| 3.5 |])) (g (o [| 1.5; 7. |])) (g (o [| 2.5; 7. |]));
  match h (o [| 4.5; 1. |]), h (o [| "x"; "y" |]) with
  | Some x, Some y -> Printf.printf "%g %s\n" x y
  | _ -> print_endline "none"
