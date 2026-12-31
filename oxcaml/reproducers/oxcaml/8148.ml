let () =
  let a = Bigarray.(Array1.create float16 c_layout 1) in
  List.iter
    (fun x -> a.{0} <- x; Printf.printf "%h\n" a.{0})
    [ 65519.99999958789; 65504.5; 171.68749381875; -4469.999817090353 ]
