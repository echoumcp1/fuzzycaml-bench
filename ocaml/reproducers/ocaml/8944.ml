module Stable = struct
  open struct module V0 = struct module U = struct let x = 5 end end end
  module V0 = V0.U
end

let () = Printf.printf "%d\n" Stable.V0.x
