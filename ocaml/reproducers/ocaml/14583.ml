(* FLAGS -linscan *)

let[@inline never] f a =
  let v1 = Array.unsafe_get a 1 in
  let v3 = Array.unsafe_get a 3 in
  let v4 = Array.unsafe_get a 4 in
  let v6 = Array.unsafe_get a 6 in
  let v7 = Array.unsafe_get a 7 in
  let v9 = Array.unsafe_get a 9 in
  let v13 = Array.unsafe_get a 13 in
  let v15 = Array.unsafe_get a 15 in
  let v17 = Array.unsafe_get a 17 in
  let v18 = Array.unsafe_get a 18 in
  let v20 = Array.unsafe_get a 20 in
  let v21 = v18 - v20 in
  let v22 = Array.unsafe_get a 2 in
  let v24 = Array.unsafe_get a 5 in
  let v25 = Array.unsafe_get a 19 in
  let v26 = Array.unsafe_get a 3 in
  let v27 = v4 - v21 in
  let v28 = Array.unsafe_get a 19 in
  let v29 = v25 + v7 in
  let v31 = v29 lxor v26 in
  let v33 = Array.unsafe_get a 9 in
  let v35 = v24 + v15 in
  let v38 = Array.unsafe_get a 15 in
  let v39 = Array.unsafe_get a 0 in
  let v40 = v22 lxor v3 in
  let v41 = Array.unsafe_get a 10 in
  let v43 = Array.unsafe_get a 10 in
  let v44 = Array.unsafe_get a 6 in
  let v46 = Array.unsafe_get a 4 in
  let v48 = v9 lxor v6 in
  let v49 = Array.unsafe_get a 5 in
  let v50 = v38 lxor v1 in
  let v51 = v13 - v35 in
  let v52 = Array.unsafe_get a 20 in
  let v53 = v39 - v17 in
  let v54 = Array.unsafe_get a 9 in
  let v55 = v51 + v44 in
  ((((((((((((((v31 * 31 + v28) * 31 + v50) * 31 + v41) * 31 + v46) * 31 + v49) * 31 + v43) * 31 + v54) * 31 + v48) * 31 + v40) * 31 + v35) * 31 + v53) * 31 + v52) * 31 + v27) * 31 + v55)

let () = Printf.printf "%d\n" (f (Array.init 21 (fun i -> (i + 1) * 1001)))
