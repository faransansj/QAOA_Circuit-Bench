module csla_adder_n16 (
    input  wire [15:0] a,
    input  wire [15:0] b,
    input  wire cin,
    output wire [15:0] sum,
    output wire cout
);
    wire [7:0] sum_low;
    wire carry_low;
    wire [7:0] sum_high_0;
    wire [7:0] sum_high_1;
    wire carry_high_0;
    wire carry_high_1;
    assign {carry_low, sum_low} = a[7:0] + b[7:0] + cin;
    assign {carry_high_0, sum_high_0} =
        a[15:8] + b[15:8] + 1'b0;
    assign {carry_high_1, sum_high_1} =
        a[15:8] + b[15:8] + 1'b1;
    assign sum[7:0] = sum_low;
    assign sum[15:8] = carry_low ? sum_high_1 : sum_high_0;
    assign cout = carry_low ? carry_high_1 : carry_high_0;
endmodule
