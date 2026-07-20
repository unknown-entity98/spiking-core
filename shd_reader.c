#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

#define N_STEPS  100
#define N_INPUTS 700

//---------- CUSTOM STRUCTS--------------
typedef struct {
    uint8_t label;
    uint8_t spikes[N_STEPS][N_INPUTS];
} SHDSample;

typedef struct{
    int n_in;
    int n_out;
    float tau;
    float threshold;
    float *V;
    float *W;
} LIFLayer;


//-----------HELPER FUNCTIONS-----------


LIFLayer lif_init(int n_in, int n_out, float tau, float threshold){
    LIFLayer layer;
    layer.n_in = n_in;
    layer.n_out = n_out;
    layer.tau = tau;
    layer.threshold = threshold;

    layer.V = malloc(n_out * sizeof(float));
    layer.W = malloc(n_out * n_in * sizeof(float));

    for(int j = 0;j < n_out; j++){
        layer.V[j] =  0.0f;
    }

    for(int k = 0;k < n_out * n_in; k++){
        layer.W[k] = (float)rand()/RAND_MAX * 0.1f;
    }

    return layer;
}

/* Returns number of samples loaded, fills *out (caller frees) */
size_t shd_load(const char *path, SHDSample **out) {
    FILE *f = fopen(path, "rb");
    uint32_t n_samples;
    /* 1. fread a uint32_t → n_samples                */
    fread(&n_samples,sizeof(uint32_t),1,f);
    /* 2. malloc n_samples * sizeof(SHDSample) → *out */
    *out = malloc(n_samples * sizeof(SHDSample));
    /* 3. fread n_samples bytes → labels              */
    fread(*out, sizeof(SHDSample), n_samples, f);
    /* 4. for each i: fread spikes[i] from grids blob */
    fclose(f);
    /* 5. fclose, return n_samples                    */
    return n_samples;
}


int lif_step(LIFLayer *layer, uint8_t *in_spikes, uint8_t *out_spikes){
    // Drive the layer with one timestep of input spikes.
    // in_spikes: binary array [n_in]
    // out_spikes: binary array [n_out], filled by this function
    // Returns number of output spikes fired this timestep.
    float dt = 1.0f;
    int count = 0;
    for(int j = 0;j < layer->n_out;j++){
        float dV_j;
        float V_j = layer->V[j];
        float input_j = 0.0f;
        for(int i = 0;i < N_INPUTS;i++){
            input_j += layer->W[j*layer->n_in + i] * in_spikes[i];
        }
        dV_j = dt/layer->tau * (-layer->V[j] + input_j);
        V_j += dV_j;

        if (V_j > layer->threshold){
            out_spikes[j] = 1;
            layer->V[j] = 0.0f;
            count++;
        } else{
            out_spikes[j] = 0;
            layer->V[j] = V_j;
        }
    }
    return count;
}



// ------------ MAIN -----------------
int main(void) {
    SHDSample *train = NULL;
    size_t n = shd_load("shd_train.bin", &train);

    LIFLayer layer = lif_init(N_INPUTS, 128, 20.0f, 1.0f);

    uint8_t out_spikes[128];
    uint64_t total = 0;

    for(int t = 0; t< N_STEPS; t++){
        total += lif_step(&layer, train[0].spikes[t], out_spikes);
    }

    printf("label: %u\n", train[0].label);
    printf("output spikes: %llu\n", (unsigned long long)total);
    
    free(train);
    free(layer.V);
    free(layer.W);
    return 0;
}
