module rca_adder_n16 (
    input  wire [15:0] a,
    input  wire [15:0] b,
    input  wire cin,
    output wire [15:0] sum,
    output wire cout
);
    wire [16:0] carry;
    assign carry[0] = cin;
    genvar i;
    generate
        for (i = 0; i < 16; i = i + 1) begin : ripple
            assign sum[i] = a[i] ^ b[i] ^ carry[i];
            assign carry[i+1] = (a[i] & b[i]) |
                                (a[i] & carry[i]) |
                                (b[i] & carry[i]);
        end
    endgenerate
    assign cout = carry[16];
endmodule
