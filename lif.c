/*
 * lif.c — Leaky Integrate-and-Fire neuron
 *
 * This is THE foundational computational primitive of neuromorphic computing.
 * Every spiking chip (Loihi 2, and analog ones going back to Mahowald &
 * Douglas 1991) implements some variant of this exact update rule.
 *
 * The idea, in one sentence: a neuron is a leaky bucket that fills up with
 * incoming current, and when it overflows past a threshold, it "spikes"
 * (fires) and resets. The leak is what gives it temporal structure — recent
 * inputs matter more than old ones, for free, because of the physics of the
 * decay, not because anything was "learned."
 *
 * State update each timestep:
 *     V(t+1) = V(t) + dt/tau * ( -V(t) + R*I(t) )
 *
 * Where:
 *   V    = membrane potential (the "charge level" of the neuron)
 *   tau  = membrane time constant (controls how fast it leaks/decays)
 *   R    = membrane resistance (scales how much input current matters)
 *   I(t) = input current at time t
 *   dt   = simulation timestep
 *
 * When V crosses V_thresh, the neuron spikes and V resets to V_reset.
 * After a spike, the neuron is "refractory" for a short period — it cannot
 * spike again immediately, just like a real biological neuron.
 */

#include <stdio.h>

#define DT          0.001   /* simulation timestep, in seconds (1ms)        */
#define TAU         0.020   /* membrane time constant, 20ms (typical)       */
#define R_MEMBRANE  1.0     /* membrane resistance                          */
#define V_THRESH    1.0     /* spike threshold                              */
#define V_RESET     0.0     /* reset potential after a spike                */
#define REFRACTORY_STEPS 5  /* timesteps neuron is "dead" after spiking     */
#define N_STEPS     500     /* total simulation steps (500ms of simulated time) */

typedef struct {
    double V;               /* current membrane potential                  */
    int refractory_timer;   /* counts down after a spike; 0 = ready to fire */
} LIFNeuron;

void neuron_init(LIFNeuron *n) {
    n->V = 0.0;
    n->refractory_timer = 0;
}

/*
 * Advance the neuron by one timestep given an input current.
 * Returns 1 if the neuron spiked this step, 0 otherwise.
 */
int neuron_step(LIFNeuron *n, double I) {
    if (n->refractory_timer > 0) {
        n->refractory_timer--;
        n->V = V_RESET;   /* held at reset during refractory period */
        return 0;
    }

    /* Leaky integration: pull V toward 0 (leak) while adding input current */
    double dV = (DT / TAU) * (-n->V + R_MEMBRANE * I);
    n->V += dV;

    if (n->V >= V_THRESH) {
        n->V = V_RESET;
        n->refractory_timer = REFRACTORY_STEPS;
        return 1;  /* SPIKE */
    }

    return 0;
}

/*
 * Generate a simple input current pattern: constant input for the first
 * half of the simulation, then a stronger pulse for the second half.
 * This lets us see the neuron's firing RATE change in response to input
 * strength -- the core way spiking neurons encode information.
 */
double input_current(int t) {
    if (t < N_STEPS / 2) {
        return 1.2;   /* moderate constant drive */
    } else {
        return 2.5;   /* stronger drive -> should spike more often */
    }
}

int main(void) {
    LIFNeuron neuron;
    LIFNeuron neuronB;
    neuron_init(&neuron);
    neuron_init(&neuronB);

    int spiked_A = 0;
    int spiked_B = 0;
    int spike_count_phase1 = 0;
    int spike_count_phase2 = 0;

    printf("t_ms\tI\tV\tspike\n");

    for (int t = 0; t < N_STEPS; t++) {
        double I = input_current(t);
        int spiked_A_now = neuron_step(&neuron, I);
        int spiked_B_now = neuron_step(&neuronB, spiked_A_now * 3.0);

        
        if (spiked_A_now) {
            spiked_A++;
            if (t < N_STEPS / 2) spike_count_phase1++;
            else                 spike_count_phase2++;
        }
        if (spiked_B_now) spiked_B++;

        /* Print every 10th step so the output is readable, plus every spike */
        if (t % 10 == 0 || spiked_A_now) {
            printf("%d\t%.2f\t%.4f\t%s\t%s\n", t, I, neuron.V, spiked_A_now ? "SPIKE-A" : "", spiked_B_now ? "SPIKE-B": "");
        }
    }

    printf("\n--- Summary ---\n");
    printf("Total spikes: %d over %d ms\n", spiked_A, N_STEPS);
    printf("Total spikes of B : %d",spiked_B);
    printf("Phase 1 (I=1.2, t=0-249ms):   %d spikes\n", spike_count_phase1);
    printf("Phase 2 (I=2.5, t=250-499ms): %d spikes\n", spike_count_phase2);
    printf("\nNotice: stronger input current => higher firing RATE.\n");
    printf("This rate-coding is one of the most basic ways spiking neurons\n");
    printf("represent information -- no learning involved, just the physics\n");
    printf("of the leaky-integrate-and-fire dynamics.\n");

    return 0;
}
