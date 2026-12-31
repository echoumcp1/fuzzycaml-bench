(* FLAGS *)
let queue = Queue.create ()
let callback (i : int) (ts : int64) = Queue.push (i, ts, ()) queue
external call : ('a -> 'b -> 'c) -> 'a -> 'b -> 'c = "caml_callback2_exn"

let main () =
  Gc.set { (Gc.get ()) with minor_heap_size = 512 };
  for i = 0 to 100_000 do call callback (-1) (Int64.of_int i) done

let () =
  Effect.Deep.match_with main () { retc = ignore; exnc = raise; effc = (fun _ -> None) };
  let i = ref 0 in
  Queue.iter (fun (_, ts, ()) -> if ts <> Int64.of_int !i then failwith "wrong value"; incr i) queue;
  Printf.printf "%d\n" !i
