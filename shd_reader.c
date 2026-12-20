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
    float* tau; //this is a pointer. in runtime, we will update this pointer to direct us to an array of tau values.
    float threshold;
    float *V;
    float *W;
} LIFLayer;

//In this LIF Layer, every Neuron can have a different tau value.


typedef enum{
    TAU_UNIFORM_FAST,
    TAU_UNIFORM_SLOW,
    TAU_HETEROGENEOUS
} TauMode;

//-----------HELPER FUNCTIONS-----------

LIFLayer lif_init(int n_in, int n_out, float threshold, TauMode tau){
    LIFLayer layer;
    layer.n_in = n_in;
    layer.n_out = n_out;
    layer.threshold = threshold;

    layer.tau = malloc(n_out * sizeof(float));
    layer.V = malloc(n_out * sizeof(float));
    layer.W = malloc(n_out * n_in * sizeof(float));

    for(int j = 0;j < n_out; j++){
        layer.V[j] =  0.0f;
    }

    for(int k = 0;k < n_out * n_in; k++){
        layer.W[k] = (float)rand()/RAND_MAX * 0.1f;
    }
    
    //sample values
    for(int j = 0;j < n_out;j++){
        if (tau == TAU_UNIFORM_FAST){
            layer.tau[j] = 20;
        }
        else if (tau == TAU_UNIFORM_SLOW){
            layer.tau[j] = 200;
        }
        else{
            layer.tau[j] = (j < n_out/2) ? 20.0f:200.0f;
        }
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
        dV_j = dt/layer->tau[j] * (-layer->V[j] + input_j);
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

void lif_reset(LIFLayer *layer){
    for(int j=0;j < layer->n_out;j++) layer->V[j] = 0.0f;
}

// ------------ MAIN -----------------
int main(void) {
    SHDSample *train = NULL;
    size_t n = shd_load("shd_train.bin", &train);
    
    TauMode modes[3] = {TAU_UNIFORM_FAST, TAU_UNIFORM_SLOW, TAU_HETEROGENEOUS};
    const char *names[3] = {"uniform fast","uniform slow", "heterogeneous"};
    
    
    for(int m = 0; m < 3; m++){
        LIFLayer layer = lif_init(N_INPUTS, 128, 0.5f, modes[m]);
        uint8_t out_spikes[128];
        uint64_t total = 0;

        for (size_t s = 0; s < n;s++){
            lif_reset(&layer);
            for(int t = 0; t< N_STEPS; t++){
                total += lif_step(&layer, train[s].spikes[t], out_spikes);
            }
            
            //just add this part to calculate 
            if (s == 0){
                float maxV = 0.0f;
                for(int j = 0;j< layer.n_out;j++){
                    if(layer.V[j] > maxV) maxV = layer.V[j];
                }
                printf("max V after sample 0: %f\n",maxV);
                break;
            }
        }

        printf("%s: %llu spikes\n", names[m], (unsigned long long)total);
        free(layer.V);
        free(layer.W);
        free(layer.tau);
    }

    free(train);
    return 0;
}
