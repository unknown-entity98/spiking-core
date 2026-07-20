import h5py
import numpy as np

N_STEPS   = 100
N_INPUTS  = 700
T_MAX     = 1.0   # seconds

def bin_sample(times, units):
    grid = np.zeros((N_STEPS, N_INPUTS), dtype=np.uint8)
    bin_indices  = np.floor(times / T_MAX * N_STEPS).astype(int)
    unit_indices = units.astype(int) - 1          # 1-indexed → 0-indexed
    
    # clip anything that lands exactly on T_MAX → bin 100 (out of bounds)
    valid = (bin_indices < N_STEPS) & (unit_indices >= 0) & (unit_indices < N_INPUTS)
    grid[bin_indices[valid], unit_indices[valid]] = 1
    return grid

def convert(h5_path, out_path):
    with h5py.File(h5_path, 'r') as f:
        times_all  = f['spikes/times'][()]
        units_all  = f['spikes/units'][()]
        labels     = f['labels'][()].astype(np.uint8)
    
    n = len(labels)
    grids = np.zeros((n, N_STEPS, N_INPUTS), dtype=np.uint8)
    
    for i in range(n):
        grids[i] = bin_sample(times_all[i][()], units_all[i][()])
    
    np.save(out_path, {'grids': grids, 'labels': labels})
    print(f'Saved {n} samples → {out_path}')


def dump_binary(npy_path, out_path):
    data = np.load(npy_path, allow_pickle = True).item()
    grids = data['grids']
    labels = data['labels']

    n = len(labels)
    with open(out_path,'wb') as f:
        np.array([n], dtype=np.uint32).tofile(f)
        for i in range(n):
            labels[i:i+1].tofile(f)
            grids[i].tofile(f)

    print(f"Binary dump: {n} samples -> {out_path}")


convert('/mnt/c/Users/DELL/Downloads/shd_train.h5', 'shd_train.npy')
convert('/mnt/c/Users/DELL/Downloads/shd_test.h5',  'shd_test.npy')


data = np.load('shd_train.npy', allow_pickle=True).item()
grids  = data['grids']
labels = data['labels']

sample = grids[0]
print('label        :', labels[0])
print('grid shape   :', sample.shape)
print('active bins  :', np.any(sample, axis=1).sum(), '/ 100')
print('total 1s     :', sample.sum())
print('sparsity     :', f"{sample.sum() / sample.size * 100:.2f}%")

# spot check: bin 0 should have channel 383 set (t=0.0, ch=384 → 384-1=383)
print('bin0 ch383   :', sample[0, 383])

dump_binary('shd_train.npy', 'shd_train.bin')
dump_binary('shd_test.npy',  'shd_test.bin')
