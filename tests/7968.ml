(* FLAGS -flambda2-result-types-all-functions *)
type 'a t = unit -> 'a node
and +'a node = Cons of 'a * 'a t
let rec append seq1 seq2 =
  let () = () in fun () ->
  match seq1 () with
  | Cons (x, next) -> Cons (x, (append next seq2))
let rec ones () = Cons (1, ones)
let () = match append ones ones () with Cons (x, _) -> print_int x
