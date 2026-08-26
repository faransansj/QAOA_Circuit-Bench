module csla_adder_n8 (
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire cin,
    output wire [7:0] sum,
    output wire cout
);
    wire [3:0] sum_low;
    wire carry_low;
    wire [3:0] sum_high_0;
    wire [3:0] sum_high_1;
    wire carry_high_0;
    wire carry_high_1;
    assign {carry_low, sum_low} = a[3:0] + b[3:0] + cin;
    assign {carry_high_0, sum_high_0} =
        a[7:4] + b[7:4] + 1'b0;
    assign {carry_high_1, sum_high_1} =
        a[7:4] + b[7:4] + 1'b1;
    assign sum[3:0] = sum_low;
    assign sum[7:4] = carry_low ? sum_high_1 : sum_high_0;
    assign cout = carry_low ? carry_high_1 : carry_high_0;
endmodule
