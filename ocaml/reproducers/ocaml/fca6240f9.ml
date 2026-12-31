exception Stop

let () =
  let n = ref 0 in
  (try for _ = max_int - 1 to max_int do incr n; if !n > 5 then raise Stop done with Stop -> ());
  Printf.printf "%d\n" !n;
  n := 0;
  (try for _ = min_int + 1 downto min_int do incr n; if !n > 5 then raise Stop done with Stop -> ());
  Printf.printf "%d\n" !n
