module min_selector (
    input  wire [4:0] pm_s00,
    input  wire [4:0] pm_s01,
    input  wire [4:0] pm_s10,
    input  wire [4:0] pm_s11,
    input  wire [7:0] hist_s00,
    input  wire [7:0] hist_s01,
    input  wire [7:0] hist_s10,
    input  wire [7:0] hist_s11,
    output reg  [7:0] output_data
);

    wire       cmp_01;
    wire       cmp_23;
    wire [4:0] m01;
    wire [4:0] m23;
    wire [1:0] id01;
    wire [1:0] id23;
    wire [1:0] best;

    // 2-level comparator tree with <= tie-breaking (S00 > S01 > S10 > S11)
    assign cmp_01 = (pm_s00 <= pm_s01);
    assign m01    = cmp_01 ? pm_s00 : pm_s01;
    assign id01   = cmp_01 ? 2'b00  : 2'b01;

    assign cmp_23 = (pm_s10 <= pm_s11);
    assign m23    = cmp_23 ? pm_s10 : pm_s11;
    assign id23   = cmp_23 ? 2'b10  : 2'b11;

    assign best   = (m01 <= m23) ? id01 : id23;

    always @(*) begin
        output_data = hist_s00;
        case (best)
            2'b00: output_data = hist_s00;
            2'b01: output_data = hist_s01;
            2'b10: output_data = hist_s10;
            2'b11: output_data = hist_s11;
        endcase
    end

endmodule
