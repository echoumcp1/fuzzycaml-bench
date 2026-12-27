external dup : 'a -> 'a = "%obj_dup"
let[@inline never] bar _ _ = ()
let[@inline never] baz () = ()
let[@inline never] foo size (x : int) arr y =
  let a = ref arr in
  let n = ref 0 in
  (try
    for i = 0 to size - 1 do
      if i > 20 then begin
        let _ = Sys.opaque_identity (Obj.dup y) in
        baz ()
      end
    done
  with _ -> ());
  bar !a !n
let[@inline never] f y =
  let n = ref 0 in
  let s = ref "a" in
  (try n := 5; let z = dup y in s := "b"; ignore (Sys.opaque_identity z); if !n > 3 then raise Exit
   with _ -> n := !n + 1);
  !n, !s
let () = foo 30 1 [| 1 |] (Obj.repr (1, 2)); let n, s = f (1, "x") in Printf.printf "%d %s\n" n s
