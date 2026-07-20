import h5py
import numpy as np

with h5py.File('/mnt/c/Users/DELL/Downloads/shd_train.h5', 'r') as f:
    times  = f['spikes/times'][0][()]
    units  = f['spikes/units'][0][()]
    label  = f['labels'][0][()]

print('label  :', label)
print('n_spikes:', len(times))
print('time range:', times.min(), '-', times.max())
print('unit range:', units.min(), '-', units.max())
print('first 10 events:')
for t, u in zip(times[:10], units[:10]):
    print(f'  t={t:.4f}s  ch={u}')


