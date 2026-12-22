// Scalar arithmetic reference tile. The host issues these operations and owns
// the operand memory in co-simulation. Timing/area of this reference ALU are
// deliberately outside the streaming-engine Yosys measurements.
module rwkv_special(
    input wire [4:0] op,
    input wire signed [63:0] a, b,
    output reg signed [63:0] result
);
    localparam ADD=0,SUB=1,MULQ=2,ABS_MAX=3,ADD64=4,MUL64=5,DIV_EVEN=6,
               SQRT=7,CLAMP=8,HALF_SCALE=9,HALF_DECODE=10,SIGMOID=11,
               TANH=12,EXP=13,RELU=14,EMBED=15,MAX_INDEX=16;
    function automatic signed [63:0] rne(input signed [63:0] x, input signed [63:0] den);
        reg signed [63:0] q,r,d;
        begin
            d=den>0?den:1;
            q=x/d;r=x%d;
            if (r<0) begin q=q-1;r=r+d;end
            rne=q+$signed({63'b0,((r>d-r)||(r==d-r&&q[0]))});
        end
    endfunction
    function automatic signed [63:0] clip(input signed [63:0] v);
        begin
            if(v>64'sd2147483647) clip=64'sd2147483647;
            else if(v < -64'sd2147483648) clip=-64'sd2147483648;
            else clip=v;
        end
    endfunction
    function automatic [31:0] integer_sqrt(input [63:0] x);
        reg [63:0] remn,root,one;
        integer i;
        begin
            remn=x;root=0;one=64'h4000000000000000;
            for(i=0;i<32;i=i+1) begin
                if(remn>=root+one) begin remn=remn-root-one;root=(root>>1)+one;end
                else root=root>>1;
                one=one>>2;
            end
            integer_sqrt=root[31:0];
        end
    endfunction
    function automatic [63:0] half_units(input [14:0] bits);
        reg [4:0] e;
        reg [9:0] f;
        begin
            e=bits[14:10];f=bits[9:0];
            if(e==0) half_units={54'b0,f};
            else half_units=({54'b0,f}+1024)<<(e-1);
        end
    endfunction
    function automatic [14:0] half_scale(input [63:0] peak);
        reg [14:0] lo,hi,mid,down;
        reg [63:0] wanted,up_dist,down_dist;
        integer i;
        begin
            wanted=peak<<8;lo=0;hi=31743;
            for(i=0;i<15;i=i+1) begin
                mid=lo+((hi-lo)>>1);
                if(127*half_units(mid)<wanted) lo=mid+1;
                else hi=mid;
            end
            down=lo==0?0:lo-1;
            up_dist=127*half_units(lo)-wanted;down_dist=wanted-127*half_units(down);
            half_scale=(up_dist<down_dist||(up_dist==down_dist&&!lo[0]))?lo:down;
        end
    endfunction

    reg signed [31:0] sigmoid_rom[0:4096],tanh_rom[0:4096],exp_rom[0:128];
    initial begin
        $readmemh("vectors/sigmoid.hex",sigmoid_rom);
        $readmemh("vectors/tanh.hex",tanh_rom);
        $readmemh("vectors/exp.hex",exp_rom);
    end
    function automatic signed [63:0] nonlinear(input [4:0] sel,input signed [63:0] v);
        reg signed [63:0] lo, hi, p, remn;
        reg signed [31:0] left, right;
        reg [12:0] idx, nxt;
        begin
            lo = sel == EXP ? -65536 : -1048576;
            hi = sel == EXP ? 0 : 1048576;
            p = (v < lo ? lo : (v > hi ? hi : v)) - lo;
            idx = p[21:9];
            remn = p & 511;
            nxt = (idx == (sel == EXP ? 128 : 4096)) ? idx : idx + 1;
            case (sel)
                EXP: begin left = exp_rom[idx[7:0]]; right = exp_rom[nxt[7:0]]; end
                TANH: begin left = tanh_rom[idx]; right = tanh_rom[nxt]; end
                default: begin left = sigmoid_rom[idx]; right = sigmoid_rom[nxt]; end
            endcase
            nonlinear = 64'(left) + rne(remn * (64'(right) - 64'(left)), 512);
        end
    endfunction
    always @* begin
        case(op)
            ADD:result=clip(a+b);
            SUB:result=clip(a-b);
            MULQ:result=clip(rne(a*b,65536));
            ABS_MAX:result=(b<0?-b:b)>a?(b<0?-b:b):a;
            ADD64:result=a+b;
            MUL64:result=a*b;
            DIV_EVEN:result=rne(a,b);
            SQRT:result={32'b0,integer_sqrt(a)};
            CLAMP:result=clip(a);
            HALF_SCALE:result={49'b0,half_scale(a)};
            HALF_DECODE:result=clip(rne(a*$signed(half_units(b[14:0])),256));
            SIGMOID,TANH,EXP:result=nonlinear(op,a);
            RELU:result=a<0?0:a;
            // Input a is a nibble, b is the positive Q24 row scale.
            EMBED:result=clip(rne($signed({{60{a[3]}},a[3:0]})*b,256));
            // Compare for greedy argmax; equal logits keep the earliest index.
            MAX_INDEX:result=(a>b)?1:0;
            default:result=0;
        endcase
    end
endmodule
