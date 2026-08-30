read_liberty /work/benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib
read_verilog /work/benchmarks/csla_nangate45_repro_v1/netlist/mapped.v
link_design carry_select_adder
read_sdc /work/benchmarks/csla_nangate45_repro_v1/constraints/baseline.sdc
puts "BEGIN_ENDPOINT CF"
report_checks -path_delay max -to [get_ports CF] -fields {input_pins} -digits 6
puts "BEGIN_ENDPOINT OF"
report_checks -path_delay max -to [get_ports OF] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[0]}
report_checks -path_delay max -to [get_ports {S[0]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[1]}
report_checks -path_delay max -to [get_ports {S[1]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[2]}
report_checks -path_delay max -to [get_ports {S[2]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[3]}
report_checks -path_delay max -to [get_ports {S[3]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[4]}
report_checks -path_delay max -to [get_ports {S[4]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[5]}
report_checks -path_delay max -to [get_ports {S[5]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[6]}
report_checks -path_delay max -to [get_ports {S[6]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[7]}
report_checks -path_delay max -to [get_ports {S[7]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[8]}
report_checks -path_delay max -to [get_ports {S[8]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[9]}
report_checks -path_delay max -to [get_ports {S[9]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[10]}
report_checks -path_delay max -to [get_ports {S[10]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[11]}
report_checks -path_delay max -to [get_ports {S[11]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[12]}
report_checks -path_delay max -to [get_ports {S[12]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[13]}
report_checks -path_delay max -to [get_ports {S[13]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[14]}
report_checks -path_delay max -to [get_ports {S[14]}] -fields {input_pins} -digits 6
puts {BEGIN_ENDPOINT S[15]}
report_checks -path_delay max -to [get_ports {S[15]}] -fields {input_pins} -digits 6
