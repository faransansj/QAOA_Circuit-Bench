module csla_reference (
    input [15:0] A,
    input [15:0] B,
    input Cin,
    output CF,
    output OF,
    output [15:0] S
);
    assign {CF, S} = A + B + Cin;
    assign OF = (~(A[15] ^ B[15])) & (S[15] ^ A[15]);
endmodule
