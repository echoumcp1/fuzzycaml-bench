let opaque = Sys.opaque_identity
let arr = opaque [| 10; 20; 30 |]
let show name n = Printf.printf "%s: %d\n" name n

let () =
  let r = ref 0 in
  (try raise (r := 1; Exit) with Exit -> ());
  show "raise" !r

let () =
  let r = ref 0 in
  let n = try arr.((r := 1; opaque 3)) with Invalid_argument _ -> !r + 10 in
  show "array get" n
