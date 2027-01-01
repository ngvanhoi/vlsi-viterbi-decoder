module smu_re (
    input  wire       clk,
    input  wire       rstn,
    input  wire       init,
    input  wire       en,
    input  wire [3:0] surv_dec,
    output wire [7:0] hist_s00,
    output wire [7:0] hist_s01,
    output wire [7:0] hist_s10,
    output wire [7:0] hist_s11
);

    // State-implicit 24-FF Register Exchange: after >=2 steps, LSB[1:0] equals state index
    reg  [7:2] h00;
    reg  [7:2] h01;
    reg  [7:2] h10;
    reg  [7:2] h11;

    wire [7:2] next_h00;
    wire [7:2] next_h01;
    wire [7:2] next_h10;
    wire [7:2] next_h11;

    assign next_h00 = {surv_dec[0] ? h01[6:2] : h00[6:2], surv_dec[0]};
    assign next_h01 = {surv_dec[1] ? h11[6:2] : h10[6:2], surv_dec[1]};
    assign next_h10 = {surv_dec[2] ? h01[6:2] : h00[6:2], surv_dec[2]};
    assign next_h11 = {surv_dec[3] ? h11[6:2] : h10[6:2], surv_dec[3]};

    assign hist_s00 = {h00, 2'b00};
    assign hist_s01 = {h01, 2'b10};
    assign hist_s10 = {h10, 2'b01};
    assign hist_s11 = {h11, 2'b11};

    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            h00 <= 6'd0;
            h01 <= 6'd0;
            h10 <= 6'd0;
            h11 <= 6'd0;
        end else if (init) begin
            h00 <= 6'd0;
            h01 <= 6'd0;
            h10 <= 6'd0;
            h11 <= 6'd0;
        end else if (en) begin
            h00 <= next_h00;
            h01 <= next_h01;
            h10 <= next_h10;
            h11 <= next_h11;
        end
    end

endmodule
