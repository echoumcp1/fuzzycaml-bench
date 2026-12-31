let[@inline never] get (a : int array) i = a.(i)

(* Many values are live when the bounds check fails, and signals and finalisers are pending. *)
let () =
  Gc.set { (Gc.get ()) with minor_heap_size = 256 };
  let sum = ref 0 in
  for i = 1 to 200_000 do
    let l = [ i; i + 1; i + 2 ] and r = ref i in
    Gc.finalise ignore r;
    (try sum := !sum + get [| 1 |] i with Invalid_argument _ -> sum := !sum + List.length l);
    sum := !sum + !r + List.hd l
  done;
  Printf.printf "%d\n" !sum
