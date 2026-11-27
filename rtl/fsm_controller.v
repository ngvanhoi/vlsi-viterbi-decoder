module fsm_controller (
    input  wire        clk,
    input  wire        rstn,
    input  wire        viterbi_enable,
    input  wire [15:0] input_data,
    output reg         output_done,
    output reg         init,
    output reg         en,
    output wire [1:0]  rx_pair
);

    localparam [1:0] ST_IDLE   = 2'b00;
    localparam [1:0] ST_LOAD   = 2'b01;
    localparam [1:0] ST_DECODE = 2'b10;
    localparam [1:0] ST_DONE   = 2'b11;

    reg  [1:0]  state;
    reg  [1:0]  next_state;
    reg  [2:0]  step_cnt;
    reg  [15:0] in_shift_reg;
    wire        cnt_done;

    assign cnt_done = (step_cnt == 3'd7);
    assign rx_pair  = in_shift_reg[15:14];

    // 1. State Register
    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            state <= ST_IDLE;
        end else begin
            state <= next_state;
        end
    end

    // 2. Next-State Logic
    always @(*) begin
        next_state = ST_IDLE;
        case (state)
            ST_IDLE: begin
                if (viterbi_enable) begin
                    next_state = ST_LOAD;
                end else begin
                    next_state = ST_IDLE;
                end
            end
            ST_LOAD: begin
                next_state = ST_DECODE;
            end
            ST_DECODE: begin
                if (cnt_done) begin
                    next_state = ST_DONE;
                end else begin
                    next_state = ST_DECODE;
                end
            end
            ST_DONE: begin
                next_state = ST_IDLE;
            end
        endcase
    end

    // 3. Moore Output Logic
    always @(*) begin
        output_done = 1'b0;
        init        = 1'b0;
        en          = 1'b0;
        case (state)
            ST_IDLE: begin
                output_done = 1'b0;
            end
            ST_LOAD: begin
                init = 1'b1;
            end
            ST_DECODE: begin
                en = 1'b1;
            end
            ST_DONE: begin
                output_done = 1'b1;
            end
        endcase
    end

    // Datapath Registers: step_cnt[2:0] and in_shift_reg[15:0]
    always @(posedge clk or negedge rstn) begin
        if (!rstn) begin
            step_cnt     <= 3'd0;
            in_shift_reg <= 16'h0000;
        end else if (init) begin
            step_cnt     <= 3'd0;
            in_shift_reg <= input_data;
        end else if (en) begin
            step_cnt     <= step_cnt + 3'd1;
            in_shift_reg <= {in_shift_reg[13:0], 2'b00};
        end
    end

endmodule
