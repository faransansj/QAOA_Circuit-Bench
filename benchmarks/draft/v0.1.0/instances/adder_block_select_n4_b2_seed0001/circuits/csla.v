module csla_adder_n4 (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire cin,
    output wire [3:0] sum,
    output wire cout
);
    wire [1:0] sum_low;
    wire carry_low;
    wire [1:0] sum_high_0;
    wire [1:0] sum_high_1;
    wire carry_high_0;
    wire carry_high_1;
    assign {carry_low, sum_low} = a[1:0] + b[1:0] + cin;
    assign {carry_high_0, sum_high_0} =
        a[3:2] + b[3:2] + 1'b0;
    assign {carry_high_1, sum_high_1} =
        a[3:2] + b[3:2] + 1'b1;
    assign sum[1:0] = sum_low;
    assign sum[3:2] = carry_low ? sum_high_1 : sum_high_0;
    assign cout = carry_low ? carry_high_1 : carry_high_0;
endmodule
