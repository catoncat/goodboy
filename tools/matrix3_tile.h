// Included repeatedly with different KERNEL, M, W and PAIRS parameters.
static void KERNEL(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {
    U height=rows-rows%M;
    U width=cols-cols%(W*2);
    if (!height || !width || inner<2 ||
       !mm_exact(left,(size_t)rows*inner) || !mm_exact(right,(size_t)inner*cols))
    {
        mm0(out,left,right,rows,inner,cols);
        return;
    }
    for (U y = 0; y < height; y += M) for (U x = 0; x < width; x += W*2) {
        float64x2_t acc[M][W] = {0};
        U k = 0;
        if (PAIRS) for (; inner-k >= 2; k+=2) {
            const F *p=right+(size_t)k*cols+x;
            float64x2_t b[W],c[W];
            for (U j=0;j<W;++j) { b[j] = vld1q_f64(p+2*j); c[j] = vld1q_f64(p+cols+2*j); }
            for (U i=0; i<M; ++i) {
                float64x2_t a=vld1q_f64(left+(size_t)(y+i)*inner+k);
                for (U j=0; j<W; ++j) {
                    acc[i][j]=vfmaq_laneq_f64(acc[i][j],b[j],a,0);
                    acc[i][j]=vfmaq_laneq_f64(acc[i][j],c[j],a,1);
                }
            }
        }
        for (; k<inner; ++k) {
            const F *p=right+(size_t)k*cols+x;
            float64x2_t b[W];
            for (U j=0;j<W;++j) b[j] = vld1q_f64(p+2*j);
            for (U i=0;i<M;++i) {
                F a=left[(size_t)(y+i)*inner+k];
                for (U j=0;j<W;++j)
                    acc[i][j]=vfmaq_n_f64(acc[i][j],b[j],a);
            }
        }
        for (U i=0;i<M;++i) for(U j=0;j<W;++j) vst1q_f64(out+(size_t)(y+i)*cols+x+2*j,acc[i][j]);
    }
    if (height!=rows) mm0(out+(size_t)height*cols,left+(size_t)height*inner,right,rows-height,inner,cols);
    if (width!=cols) for (U y=0;y<height;++y) for (U x=width;x<cols;++x) {
        F acc=0;
        for(U k=0;k<inner;++k) acc+=left[(size_t)y*inner+k]*right[(size_t)k*cols+x];
        out[(size_t)y*cols+x]=acc;
    }
}
