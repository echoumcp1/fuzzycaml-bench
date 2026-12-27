let[@inline never] f (c : #(int * unit# * bool)) (g : int -> bool) =
  match c with
  | (#(x, #(), true) | #(x, #(), false)) when g x -> 1
  | (#(y, #(), true) | #(y, #(), false)) when g y -> 2
  | _ -> 3
let () = print_int (f #(5, #(), true) (fun _ -> false))
