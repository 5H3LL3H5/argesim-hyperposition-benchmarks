"""Reproducible Cornell export parity audit. Reads movies, writes no pixels."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import numpy as np

N0,N1=1020,1176
PAD=10
H,W=140,210

def binary_hash(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()

def run(args):
    return subprocess.check_output(args)

def get_frames(p):
    return json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
        "-show_entries","frame=best_effort_timestamp_time,pts_time,repeat_pict,interlaced_frame",
        "-of","json",str(p)]))["frames"]

def thumbnail_frames(p):
    b=run(["ffmpeg","-v","error","-i",str(p),"-filter_threads","1","-vf",
        f"select=between(n\\,{N0-PAD}\\,{N1+PAD}),scale={W}:{H}:flags=area",
        "-frames:v",str(N1-N0+1+2*PAD),"-fps_mode","passthrough","-pix_fmt","gray",
        "-f","rawvideo","-"])
    return np.frombuffer(b,dtype=np.uint8).reshape(N1-N0+1+2*PAD,H,W)

def correlation(x,y):
    X=x.reshape(len(x),-1).astype(float);Y=y.reshape(len(y),-1).astype(float)
    X-=X.mean(axis=1,keepdims=True);Y-=Y.mean(axis=1,keepdims=True)
    return (X*Y).sum(axis=1)/(np.linalg.norm(X,axis=1)*np.linalg.norm(Y,axis=1))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mpeg1",type=Path);p.add_argument("mpeg2",type=Path)
    a=p.parse_args()
    entries=[get_frames(x) for x in [a.mpeg1,a.mpeg2]]
    images=[thumbnail_frames(x) for x in [a.mpeg1,a.mpeg2]]
    l,h=PAD,PAD+N1-N0+1
    rois={'phil_top':(3,64,52,103),'phob_top':(3,64,107,157),
          'phil_side':(68,139,52,103),'phob_side':(68,139,107,157)}
    lags=np.arange(-6,7);panels={}
    for name,(y0,y1,x0,x1) in rois.items():
        left,right=[v[:,y0:y1,x0:x1] for v in images]
        S=np.stack([correlation(left[l:h],right[l+d:h+d]) for d in lags])
        means=S.mean(axis=1);best=np.argmax(means)
        assert lags[best]==0 and means[6]>max(np.delete(means,6))
        panels[name]={'roi_pixels_xyxy':[x0,y0,x1,y1],
          'mean_zero_lag_correlation':float(means[6]),'highest_nonzero_mean_correlation':float(max(np.delete(means,6))),
          'median_zero_lag_correlation':float(np.median(S[6])),
          'lowest_zero_lag_correlation':float(min(S[6])),
          'frames_both_exports_most_related_at_zero_lag':int(np.count_nonzero(np.argmax(S,axis=0)==6)),
          'exact_consecutive_duplicate_roi_raster_pairs_counts':[
             int(np.count_nonzero(np.all(t[l+1:h]==t[l:h-1],axis=(1,2)))) for t in (left,right)]}
    ts=[]
    for frames in entries:
        selection=frames[N0:N1+1]
        assert len(selection)==N1-N0+1
        values=np.array([float(d['best_effort_timestamp_time']) for d in selection])
        assert np.all(np.diff(values)>0)
        assert all(d['repeat_pict']==0 and d['interlaced_frame']==0 for d in selection)
        ts.append(values)
    np.testing.assert_array_equal(*ts)
    summary={'status':'VERIFIED exported picture-index parity; HOLD original acquisition mapping',
              'data_scope':'No source imagery serialized. Correlation checks corresponding panels across encoding files, not original side-vs-top camera trigger offset.',
              'ffmpeg':run(['ffmpeg','-version']).decode().splitlines()[0],
              'files':[{'name':x.name,'sha256':binary_hash(x),'decoded_frames':len(frames)}
                       for x,frames in zip([a.mpeg1,a.mpeg2],entries)],
              'analyzed_decoded_indices_inclusive':[N0,N1],
              'playback_step_us_rounded_distinct':list(map(int,np.unique(np.rint(np.diff(ts[0])*1e6)))),
              'best_effort_timestamp_first_decoded_picture_s':float(entries[1][0]['best_effort_timestamp_time']),
              'pinch_observed_side_bracket_frame_indices':[1175,1176],
              'pinch_bracket_raw_decoded_pts_s':[float(entries[1][i]['best_effort_timestamp_time']) for i in [1175,1176]],
              'pinch_bracket_first_picture_relative_ms':[i*1001/30 for i in [1175,1176]],
              'thumbnail_width_height':[W,H],'lag_search':[int(lags.min()),int(lags.max())],
              'panels':panels,'physical_time_claim':'NONE',
              'primary_sources':['https://arxiv.org/pdf/0810.1888','https://doi.org/10.1063/1.3272264']}
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
