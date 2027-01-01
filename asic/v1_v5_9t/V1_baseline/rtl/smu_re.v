module smu_re (
    input  wire       clk,
    input  wire       rstn,
    input  wire       init,
    input  wire       en,
    input  wire [3:0] surv_dec,
    output reg  [7:0] hist_s00,
    output reg  [7:0] hist_s01,
    output reg  [7:0] hist_s10,
    output reg  [7:0] hist_s11
);

    wire [7:0] next_hist_s00;
    wire [7:0] next_hist_s01;
    wire [7:0] next_hist_s10;
    wire [7:0] next_hist_s11;

    assign next_hist_s00 = {surv_dec[0] ? hist_s01[6:0] : hist_s00[6:0], 1'b0};
    assign next_hist_s01 = {surv_dec[1] ? hist_s11[6:0] : hist_s10[6:0], 1'b0};
    assign next_hist_s10 = {surv_dec[2] ? hist_s01[6:0] : hist_s00[6:0], 1'b1};
    assign next_hist_s11 = {surv_dec[3] ? hist_s11[6:0] : hist_s10[6:0], 1'b1};

    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            hist_s00 <= 8'h00;
            hist_s01 <= 8'h00;
            hist_s10 <= 8'h00;
            hist_s11 <= 8'h00;
        end else if (init) begin
            hist_s00 <= 8'h00;
            hist_s01 <= 8'h00;
            hist_s10 <= 8'h00;
            hist_s11 <= 8'h00;
        end else if (en) begin
            hist_s00 <= next_hist_s00;
            hist_s01 <= next_hist_s01;
            hist_s10 <= next_hist_s10;
            hist_s11 <= next_hist_s11;
        end
    end

endmodule
