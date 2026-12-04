// C++20 event-calendar benchmark & parity verifier comparing:
// BinaryHeap, IndexedHeap, DaryHeap(d=4), CalendarQueue, and BucketCalendar.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

struct EventKey {
    double time = 0.0;
    int priority = 0;
    std::uint64_t seq = 0;
    std::uint64_t id = 0;

    bool precedes(const EventKey& other, std::uint64_t& cmp_count) const {
        ++cmp_count;
        if (time != other.time) {
            return time < other.time;
        }
        if (priority != other.priority) {
            return priority < other.priority;
        }
        return seq < other.seq;
    }

    bool operator==(const EventKey& other) const {
        return time == other.time && priority == other.priority && seq == other.seq &&
               id == other.id;
    }
};

struct BenchStats {
    std::string name;
    std::uint64_t ops = 0;
    double wall_s = 0.0;
    double ops_per_s = 0.0;
    std::uint64_t comparisons = 0;
    std::uint64_t cancels = 0;
    std::uint64_t reschedules = 0;
    std::uint64_t resizes = 0;
    std::uint64_t stale_skips = 0;
    std::size_t approx_bytes = 0;
    std::size_t rss_kb = 0;
};

std::size_t read_rss_kb() {
    std::ifstream in("/proc/self/status");
    std::string line;
    while (std::getline(in, line)) {
        if (line.rfind("VmRSS:", 0) == 0) {
            std::istringstream iss(line.substr(6));
            std::size_t kb = 0;
            iss >> kb;
            return kb;
        }
    }
    return 0;
}

// 1. BinaryHeapCalendar (lazy tombstone cancellation)
class BinaryHeapCalendar {
public:
    using Handle = std::size_t;

    std::uint64_t comparisons = 0;
    std::uint64_t cancels = 0;
    std::uint64_t reschedules = 0;
    std::uint64_t resizes = 0;
    std::uint64_t stale_skips = 0;

    void reserve(std::size_t n) {
        records_.reserve(n);
        heap_.reserve(n * 2);
    }

    Handle push(double t, int prio, std::uint64_t id) {
        const Handle h = records_.size();
        const std::uint64_t seq = seq_++;
        records_.push_back({{t, prio, seq, id}, 0, true});
        heap_.push_back({records_[h].key, h, 0});
        sift_up(heap_.size() - 1);
        ++live_;
        return h;
    }

    bool empty() const { return live_ == 0; }

    bool pop(EventKey& out) {
        skip_stale();
        if (heap_.empty()) {
            return false;
        }
        const Slot top = heap_[0];
        heap_[0] = heap_.back();
        heap_.pop_back();
        if (!heap_.empty()) {
            sift_down(0);
        }
        records_[top.handle].active = false;
        --live_;
        out = top.key;
        return true;
    }

    bool cancel(Handle h) {
        if (h >= records_.size() || !records_[h].active) {
            return false;
        }
        records_[h].active = false;
        --live_;
        ++cancels;
        maybe_compact();
        return true;
    }

    void reschedule(Handle h, double new_t, int new_prio) {
        if (h >= records_.size() || !records_[h].active) {
            throw std::runtime_error("cannot reschedule inactive handle");
        }
        records_[h].key.time = new_t;
        records_[h].key.priority = new_prio;
        records_[h].key.seq = seq_++;
        ++records_[h].version;
        heap_.push_back({records_[h].key, h, records_[h].version});
        sift_up(heap_.size() - 1);
        ++reschedules;
        maybe_compact();
    }

    std::size_t approx_bytes() const {
        return records_.capacity() * sizeof(Record) + heap_.capacity() * sizeof(Slot);
    }

private:
    struct Record {
        EventKey key;
        std::uint64_t version = 0;
        bool active = false;
    };
    struct Slot {
        EventKey key;
        Handle handle = 0;
        std::uint64_t version = 0;
    };

    std::vector<Record> records_;
    std::vector<Slot> heap_;
    std::uint64_t seq_ = 0;
    std::size_t live_ = 0;

    bool slot_less(const Slot& a, const Slot& b) {
        return a.key.precedes(b.key, comparisons);
    }

    void sift_up(std::size_t idx) {
        while (idx > 0) {
            const std::size_t parent = (idx - 1) >> 1;
            if (slot_less(heap_[idx], heap_[parent])) {
                std::swap(heap_[idx], heap_[parent]);
                idx = parent;
            } else {
                break;
            }
        }
    }

    void sift_down(std::size_t idx) {
        const std::size_t n = heap_.size();
        while (true) {
            const std::size_t left = (idx << 1) + 1;
            if (left >= n) {
                break;
            }
            std::size_t smallest = left;
            const std::size_t right = left + 1;
            if (right < n && slot_less(heap_[right], heap_[left])) {
                smallest = right;
            }
            if (slot_less(heap_[smallest], heap_[idx])) {
                std::swap(heap_[idx], heap_[smallest]);
                idx = smallest;
            } else {
                break;
            }
        }
    }

    void skip_stale() {
        while (!heap_.empty()) {
            const Slot& s = heap_[0];
            const Record& r = records_[s.handle];
            if (r.active && r.version == s.version) {
                break;
            }
            heap_[0] = heap_.back();
            heap_.pop_back();
            if (!heap_.empty()) {
                sift_down(0);
            }
            ++stale_skips;
        }
    }

    void maybe_compact() {
        if (heap_.size() > std::max<std::size_t>(128, live_ * 2 + 64)) {
            std::vector<Slot> rebuilt;
            rebuilt.reserve(live_);
            for (const Slot& s : heap_) {
                const Record& r = records_[s.handle];
                if (r.active && r.version == s.version) {
                    rebuilt.push_back(s);
                } else {
                    ++stale_skips;
                }
            }
            heap_.swap(rebuilt);
            for (std::size_t i = heap_.size() / 2; i-- > 0;) {
                sift_down(i);
            }
            ++resizes;
        }
    }
};

// 2 & 3. Intrusive D-ary Heap (D=2 -> IndexedHeap, D=4 -> DaryHeap)
template <std::size_t D>
class IntrusiveDaryHeapCalendar {
public:
    static_assert(D >= 2, "branching factor D must be >= 2");
    using Handle = std::size_t;

    std::uint64_t comparisons = 0;
    std::uint64_t cancels = 0;
    std::uint64_t reschedules = 0;
    std::uint64_t resizes = 0;
    std::uint64_t stale_skips = 0;

    void reserve(std::size_t n) {
        nodes_.reserve(n);
        heap_.reserve(n);
    }

    Handle push(double t, int prio, std::uint64_t id) {
        const Handle h = nodes_.size();
        const std::size_t pos = heap_.size();
        nodes_.push_back({{t, prio, seq_++, id}, pos});
        heap_.push_back(h);
        sift_up(pos);
        return h;
    }

    bool empty() const { return heap_.empty(); }

    bool pop(EventKey& out) {
        if (heap_.empty()) {
            return false;
        }
        const Handle top_h = heap_[0];
        out = nodes_[top_h].key;
        nodes_[top_h].pos = kInvalid;
        const Handle last_h = heap_.back();
        heap_.pop_back();
        if (!heap_.empty()) {
            heap_[0] = last_h;
            nodes_[last_h].pos = 0;
            sift_down(0);
        }
        return true;
    }

    bool cancel(Handle h) {
        if (h >= nodes_.size() || nodes_[h].pos == kInvalid) {
            return false;
        }
        const std::size_t idx = nodes_[h].pos;
        nodes_[h].pos = kInvalid;
        const Handle last_h = heap_.back();
        heap_.pop_back();
        if (idx < heap_.size()) {
            heap_[idx] = last_h;
            nodes_[last_h].pos = idx;
            sift_up(idx);
            sift_down(nodes_[last_h].pos);
        }
        ++cancels;
        return true;
    }

    void reschedule(Handle h, double new_t, int new_prio) {
        if (h >= nodes_.size() || nodes_[h].pos == kInvalid) {
            throw std::runtime_error("cannot reschedule inactive handle");
        }
        nodes_[h].key.time = new_t;
        nodes_[h].key.priority = new_prio;
        nodes_[h].key.seq = seq_++;
        const std::size_t idx = nodes_[h].pos;
        sift_up(idx);
        sift_down(nodes_[h].pos);
        ++reschedules;
    }

    std::size_t approx_bytes() const {
        return nodes_.capacity() * sizeof(Node) + heap_.capacity() * sizeof(Handle);
    }

private:
    static constexpr std::size_t kInvalid = std::numeric_limits<std::size_t>::max();
    struct Node {
        EventKey key;
        std::size_t pos = kInvalid;
    };

    std::vector<Node> nodes_;
    std::vector<Handle> heap_;
    std::uint64_t seq_ = 0;

    void swap_pos(std::size_t i, std::size_t j) {
        const Handle hi = heap_[i];
        const Handle hj = heap_[j];
        heap_[i] = hj;
        heap_[j] = hi;
        nodes_[hi].pos = j;
        nodes_[hj].pos = i;
    }

    void sift_up(std::size_t idx) {
        while (idx > 0) {
            const std::size_t parent = (idx - 1) / D;
            if (nodes_[heap_[idx]].key.precedes(nodes_[heap_[parent]].key, comparisons)) {
                swap_pos(idx, parent);
                idx = parent;
            } else {
                break;
            }
        }
    }

    void sift_down(std::size_t idx) {
        const std::size_t n = heap_.size();
        while (true) {
            const std::size_t first = D * idx + 1;
            if (first >= n) {
                break;
            }
            const std::size_t last = std::min(n, first + D);
            std::size_t smallest = first;
            for (std::size_t c = first + 1; c < last; ++c) {
                if (nodes_[heap_[c]].key.precedes(nodes_[heap_[smallest]].key, comparisons)) {
                    smallest = c;
                }
            }
            if (nodes_[heap_[smallest]].key.precedes(nodes_[heap_[idx]].key, comparisons)) {
                swap_pos(idx, smallest);
                idx = smallest;
            } else {
                break;
            }
        }
    }
};

using IndexedHeapCalendar = IntrusiveDaryHeapCalendar<2>;
using DaryHeapCalendar = IntrusiveDaryHeapCalendar<4>;

// 4. Brown (1988) CalendarQueue
class CalendarQueue {
public:
    using Handle = std::size_t;

    std::uint64_t comparisons = 0;
    std::uint64_t cancels = 0;
    std::uint64_t reschedules = 0;
    std::uint64_t resizes = 0;
    std::uint64_t stale_skips = 0;

    explicit CalendarQueue(std::size_t init_buckets = 8, double init_width = 1.0)
        : nbuckets_(init_buckets),
          width_(init_width),
          buckets_(init_buckets) {}

    void reserve(std::size_t n) { records_.reserve(n); }

    Handle push(double t, int prio, std::uint64_t id) {
        const Handle h = records_.size();
        records_.push_back({{t, prio, seq_++, id}, 0, true});
        ++live_;
        if (live_ > 2 * nbuckets_ && nbuckets_ < kMaxBuckets) {
            resize(nbuckets_ * 2);
        } else {
            const std::int64_t ep = epoch_of(t);
            if (live_ == 1 || ep < current_epoch_) {
                current_epoch_ = ep;
            }
            const std::size_t b = bucket_for_epoch(ep);
            bucket_push(buckets_[b], {records_[h].key, h, 0});
        }
        return h;
    }

    bool empty() const { return live_ == 0; }

    bool pop(EventKey& out) {
        if (live_ == 0) {
            return false;
        }
        std::size_t found_b = 0;
        if (!find_next_bucket(found_b)) {
            return false;
        }
        auto& b = buckets_[found_b];
        const Slot top = b[0];
        b[0] = b.back();
        b.pop_back();
        if (!b.empty()) {
            bucket_sift_down(b, 0);
        }
        records_[top.handle].active = false;
        --live_;
        out = top.key;
        if (live_ > 0 && nbuckets_ > kMinBuckets && live_ < nbuckets_ / 2) {
            resize(nbuckets_ / 2);
        }
        return true;
    }

    bool cancel(Handle h) {
        if (h >= records_.size() || !records_[h].active) {
            return false;
        }
        records_[h].active = false;
        --live_;
        ++cancels;
        if (live_ > 0 && nbuckets_ > kMinBuckets && live_ < nbuckets_ / 2) {
            resize(nbuckets_ / 2);
        }
        return true;
    }

    void reschedule(Handle h, double new_t, int new_prio) {
        if (h >= records_.size() || !records_[h].active) {
            throw std::runtime_error("cannot reschedule inactive handle");
        }
        records_[h].key.time = new_t;
        records_[h].key.priority = new_prio;
        records_[h].key.seq = seq_++;
        ++records_[h].version;
        const std::int64_t ep = epoch_of(new_t);
        if (ep < current_epoch_) {
            current_epoch_ = ep;
        }
        const std::size_t b = bucket_for_epoch(ep);
        bucket_push(buckets_[b], {records_[h].key, h, records_[h].version});
        ++reschedules;
    }

    std::size_t approx_bytes() const {
        std::size_t bytes = records_.capacity() * sizeof(Record) +
                            buckets_.capacity() * sizeof(std::vector<Slot>);
        for (const auto& b : buckets_) {
            bytes += b.capacity() * sizeof(Slot);
        }
        return bytes;
    }

private:
    static constexpr std::size_t kMinBuckets = 4;
    static constexpr std::size_t kMaxBuckets = 65536;

    struct Record {
        EventKey key;
        std::uint64_t version = 0;
        bool active = false;
    };
    struct Slot {
        EventKey key;
        Handle handle = 0;
        std::uint64_t version = 0;
    };

    std::size_t nbuckets_ = 8;
    double width_ = 1.0;
    std::int64_t current_epoch_ = 0;
    std::vector<Record> records_;
    std::vector<std::vector<Slot>> buckets_;
    std::uint64_t seq_ = 0;
    std::size_t live_ = 0;

    std::int64_t epoch_of(double t) const {
        const double v = std::floor(t / width_);
        if (!std::isfinite(v) || v > 1.0e15) {
            return 1000000000000000LL;
        }
        if (v < -1.0e15) {
            return -1000000000000000LL;
        }
        return static_cast<std::int64_t>(v);
    }

    std::size_t bucket_for_epoch(std::int64_t ep) const {
        const std::int64_t m = static_cast<std::int64_t>(nbuckets_);
        const std::int64_t r = ((ep % m) + m) % m;
        return static_cast<std::size_t>(r);
    }

    void bucket_push(std::vector<Slot>& b, const Slot& s) {
        b.push_back(s);
        std::size_t idx = b.size() - 1;
        while (idx > 0) {
            const std::size_t parent = (idx - 1) >> 1;
            if (b[idx].key.precedes(b[parent].key, comparisons)) {
                std::swap(b[idx], b[parent]);
                idx = parent;
            } else {
                break;
            }
        }
    }

    void bucket_sift_down(std::vector<Slot>& b, std::size_t idx) {
        const std::size_t n = b.size();
        while (true) {
            const std::size_t left = (idx << 1) + 1;
            if (left >= n) {
                break;
            }
            std::size_t smallest = left;
            const std::size_t right = left + 1;
            if (right < n && b[right].key.precedes(b[left].key, comparisons)) {
                smallest = right;
            }
            if (b[smallest].key.precedes(b[idx].key, comparisons)) {
                std::swap(b[idx], b[smallest]);
                idx = smallest;
            } else {
                break;
            }
        }
    }

    void clean_head(std::vector<Slot>& b) {
        while (!b.empty()) {
            const Slot& s = b[0];
            const Record& r = records_[s.handle];
            if (r.active && r.version == s.version) {
                break;
            }
            b[0] = b.back();
            b.pop_back();
            if (!b.empty()) {
                bucket_sift_down(b, 0);
            }
            ++stale_skips;
        }
    }

    bool find_next_bucket(std::size_t& out_b) {
        for (std::size_t step = 0; step < nbuckets_; ++step) {
            const std::size_t b = bucket_for_epoch(current_epoch_);
            clean_head(buckets_[b]);
            if (!buckets_[b].empty()) {
                const std::int64_t ep = epoch_of(buckets_[b][0].key.time);
                if (ep <= current_epoch_) {
                    current_epoch_ = ep;
                    out_b = b;
                    return true;
                }
            }
            ++current_epoch_;
        }

        bool found = false;
        std::size_t best_b = 0;
        EventKey best_k{};
        for (std::size_t b = 0; b < nbuckets_; ++b) {
            clean_head(buckets_[b]);
            if (!buckets_[b].empty()) {
                if (!found || buckets_[b][0].key.precedes(best_k, comparisons)) {
                    found = true;
                    best_b = b;
                    best_k = buckets_[b][0].key;
                }
            }
        }
        if (!found) {
            return false;
        }
        current_epoch_ = epoch_of(best_k.time);
        out_b = best_b;
        return true;
    }

    void resize(std::size_t new_nbuckets) {
        new_nbuckets = std::clamp(new_nbuckets, kMinBuckets, kMaxBuckets);
        std::vector<double> times;
        std::vector<Handle> live_handles;
        times.reserve(live_);
        live_handles.reserve(live_);
        for (Handle h = 0; h < records_.size(); ++h) {
            if (records_[h].active) {
                live_handles.push_back(h);
                times.push_back(records_[h].key.time);
            }
        }
        if (times.size() >= 2) {
            const std::size_t sample_n = std::min<std::size_t>(times.size(), 25);
            std::partial_sort(times.begin(), times.begin() + static_cast<std::ptrdiff_t>(sample_n),
                              times.end());
            double sum = 0.0;
            std::size_t cnt = 0;
            for (std::size_t i = 0; i + 1 < sample_n; ++i) {
                const double d = times[i + 1] - times[i];
                if (d > 0.0 && std::isfinite(d)) {
                    sum += d;
                    ++cnt;
                }
            }
            if (cnt > 0) {
                const double avg = sum / static_cast<double>(cnt);
                double fsum = 0.0;
                std::size_t fcnt = 0;
                for (std::size_t i = 0; i + 1 < sample_n; ++i) {
                    const double d = times[i + 1] - times[i];
                    if (d > 0.0 && d <= 3.0 * avg) {
                        fsum += d;
                        ++fcnt;
                    }
                }
                const double w = (fcnt > 0) ? (fsum / static_cast<double>(fcnt)) : avg;
                width_ = (w > 0.0 && std::isfinite(w)) ? w : 1.0;
            }
        }

        nbuckets_ = new_nbuckets;
        buckets_.assign(nbuckets_, {});
        std::int64_t min_ep = std::numeric_limits<std::int64_t>::max();
        for (Handle h : live_handles) {
            const Record& r = records_[h];
            const std::int64_t ep = epoch_of(r.key.time);
            min_ep = std::min(min_ep, ep);
            bucket_push(buckets_[bucket_for_epoch(ep)], {r.key, h, r.version});
        }
        current_epoch_ = live_handles.empty() ? 0 : min_ep;
        ++resizes;
    }
};

// 5. Sliding-Horizon BucketCalendar with underflow/overflow promotion
class BucketCalendar {
public:
    using Handle = std::size_t;

    std::uint64_t comparisons = 0;
    std::uint64_t cancels = 0;
    std::uint64_t reschedules = 0;
    std::uint64_t resizes = 0;
    std::uint64_t stale_skips = 0;

    explicit BucketCalendar(double width = 0.5, std::size_t num_buckets = 512, double start = 0.0)
        : initial_width_(width),
          width_(width),
          start_(start),
          buckets_(num_buckets) {}

    void reserve(std::size_t n) { records_.reserve(n); }

    Handle push(double t, int prio, std::uint64_t id) {
        const Handle h = records_.size();
        records_.push_back({{t, prio, seq_++, id}, 0, true});
        ++live_;
        place({records_[h].key, h, 0});
        return h;
    }

    bool empty() const { return live_ == 0; }

    bool pop(EventKey& out) {
        if (live_ == 0) {
            return false;
        }
        auto* heap = next_heap();
        if (heap == nullptr) {
            return false;
        }
        const Slot top = (*heap)[0];
        (*heap)[0] = heap->back();
        heap->pop_back();
        --slot_count_;
        if (!heap->empty()) {
            heap_sift_down(*heap, 0);
        }
        records_[top.handle].active = false;
        --live_;
        out = top.key;
        return true;
    }

    bool cancel(Handle h) {
        if (h >= records_.size() || !records_[h].active) {
            return false;
        }
        records_[h].active = false;
        --live_;
        ++cancels;
        maybe_compact();
        return true;
    }

    void reschedule(Handle h, double new_t, int new_prio) {
        if (h >= records_.size() || !records_[h].active) {
            throw std::runtime_error("cannot reschedule inactive handle");
        }
        records_[h].key.time = new_t;
        records_[h].key.priority = new_prio;
        records_[h].key.seq = seq_++;
        ++records_[h].version;
        place({records_[h].key, h, records_[h].version});
        ++reschedules;
        maybe_compact();
    }

    std::size_t approx_bytes() const {
        std::size_t bytes = records_.capacity() * sizeof(Record) +
                            buckets_.capacity() * sizeof(std::vector<Slot>) +
                            underflow_.capacity() * sizeof(Slot) +
                            overflow_.capacity() * sizeof(Slot);
        for (const auto& b : buckets_) {
            bytes += b.capacity() * sizeof(Slot);
        }
        return bytes;
    }

private:
    struct Record {
        EventKey key;
        std::uint64_t version = 0;
        bool active = false;
    };
    struct Slot {
        EventKey key;
        Handle handle = 0;
        std::uint64_t version = 0;
    };

    double initial_width_ = 0.5;
    double width_ = 0.5;
    double start_ = 0.0;
    std::size_t cur_bucket_ = 0;
    std::vector<Record> records_;
    std::vector<std::vector<Slot>> buckets_;
    std::vector<Slot> underflow_;
    std::vector<Slot> overflow_;
    std::uint64_t seq_ = 0;
    std::size_t live_ = 0;
    std::size_t slot_count_ = 0;

    void heap_push(std::vector<Slot>& h, const Slot& s) {
        h.push_back(s);
        std::size_t idx = h.size() - 1;
        while (idx > 0) {
            const std::size_t p = (idx - 1) >> 1;
            if (h[idx].key.precedes(h[p].key, comparisons)) {
                std::swap(h[idx], h[p]);
                idx = p;
            } else {
                break;
            }
        }
    }

    void heap_sift_down(std::vector<Slot>& h, std::size_t idx) {
        const std::size_t n = h.size();
        while (true) {
            const std::size_t left = (idx << 1) + 1;
            if (left >= n) {
                break;
            }
            std::size_t smallest = left;
            const std::size_t right = left + 1;
            if (right < n && h[right].key.precedes(h[left].key, comparisons)) {
                smallest = right;
            }
            if (h[smallest].key.precedes(h[idx].key, comparisons)) {
                std::swap(h[idx], h[smallest]);
                idx = smallest;
            } else {
                break;
            }
        }
    }

    void clean_heap(std::vector<Slot>& h) {
        while (!h.empty()) {
            const Slot& s = h[0];
            const Record& r = records_[s.handle];
            if (r.active && r.version == s.version) {
                break;
            }
            h[0] = h.back();
            h.pop_back();
            --slot_count_;
            if (!h.empty()) {
                heap_sift_down(h, 0);
            }
            ++stale_skips;
        }
    }

    void place(const Slot& s) {
        ++slot_count_;
        const double scaled = (s.key.time - start_) / width_;
        if (!std::isfinite(scaled)) {
            if (scaled < 0.0) {
                heap_push(underflow_, s);
            } else {
                heap_push(overflow_, s);
            }
            return;
        }
        const double off = std::floor(scaled);
        if (off < 0.0) {
            heap_push(underflow_, s);
        } else if (off >= static_cast<double>(buckets_.size())) {
            heap_push(overflow_, s);
        } else {
            const std::size_t idx = static_cast<std::size_t>(off);
            if (idx < cur_bucket_) {
                cur_bucket_ = idx;
            }
            heap_push(buckets_[idx], s);
        }
    }

    bool rebalance_overflow() {
        std::vector<Slot> live;
        live.reserve(overflow_.size());
        for (const Slot& s : overflow_) {
            const Record& r = records_[s.handle];
            if (r.active && r.version == s.version) {
                live.push_back(s);
            } else {
                ++stale_skips;
            }
        }
        slot_count_ -= overflow_.size();
        overflow_.clear();
        if (live.empty()) {
            return false;
        }
        std::vector<double> times;
        times.reserve(live.size());
        for (const Slot& s : live) {
            times.push_back(s.key.time);
        }
        std::sort(times.begin(), times.end());
        const double min_t = times.front();
        start_ = min_t;
        cur_bucket_ = 0;
        if (times.size() > 1) {
            const std::size_t hi_idx = static_cast<std::size_t>(
                0.95 * static_cast<double>(times.size() - 1));
            const double span_95 = times[hi_idx] - min_t;
            if (span_95 > 0.0 && std::isfinite(span_95)) {
                const double nw =
                    span_95 / static_cast<double>(std::max<std::size_t>(1, buckets_.size() - 1));
                width_ = (nw > 1.0e-12 && std::isfinite(nw)) ? nw : initial_width_;
            } else {
                width_ = initial_width_;
            }
        } else {
            width_ = initial_width_;
        }
        for (const Slot& s : live) {
            place(s);
        }
        ++resizes;
        for (const auto& b : buckets_) {
            if (!b.empty()) {
                return true;
            }
        }
        return false;
    }

    bool maybe_rebalance_dense_bucket(std::size_t bidx) {
        auto& b = buckets_[bidx];
        if (b.size() <= std::max<std::size_t>(256, live_ / 4)) {
            return false;
        }
        double bmin = b[0].key.time;
        double bmax = b[0].key.time;
        for (const Slot& s : b) {
            bmin = std::min(bmin, s.key.time);
            bmax = std::max(bmax, s.key.time);
        }
        const double bspan = bmax - bmin;
        if (!(bspan > 0.0) || !std::isfinite(bspan)) {
            return false;
        }
        const double candidate_w =
            bspan / static_cast<double>(std::max<std::size_t>(1, buckets_.size() - 1));
        if (!(candidate_w > 1.0e-12) || candidate_w >= 0.25 * width_) {
            return false;
        }
        std::vector<Slot> live;
        live.reserve(live_);
        auto collect = [&](std::vector<Slot>& h) {
            for (const Slot& s : h) {
                const Record& r = records_[s.handle];
                if (r.active && r.version == s.version) {
                    live.push_back(s);
                } else {
                    ++stale_skips;
                }
            }
            h.clear();
        };
        collect(underflow_);
        for (std::size_t i = cur_bucket_; i < buckets_.size(); ++i) {
            collect(buckets_[i]);
        }
        collect(overflow_);
        slot_count_ = 0;
        if (live.empty()) {
            return false;
        }
        std::vector<double> times;
        times.reserve(live.size());
        for (const Slot& s : live) {
            times.push_back(s.key.time);
        }
        std::sort(times.begin(), times.end());
        start_ = times.front();
        const std::size_t hi_idx = static_cast<std::size_t>(
            0.95 * static_cast<double>(times.size() - 1));
        const double span_95 = times[hi_idx] - start_;
        if (span_95 > 0.0 && std::isfinite(span_95)) {
            const double nw =
                span_95 / static_cast<double>(std::max<std::size_t>(1, buckets_.size() - 1));
            if (nw > 1.0e-12 && std::isfinite(nw)) {
                width_ = nw;
            }
        }
        cur_bucket_ = 0;
        for (const Slot& s : live) {
            place(s);
        }
        ++resizes;
        return true;
    }

    void maybe_compact() {
        if (slot_count_ <= std::max<std::size_t>(128, live_ * 2 + 64)) {
            return;
        }
        std::size_t kept = 0;
        std::size_t removed = 0;
        auto filter_heap = [&](std::vector<Slot>& h) {
            if (h.empty()) {
                return;
            }
            std::vector<Slot> live;
            live.reserve(h.size());
            for (const Slot& s : h) {
                const Record& r = records_[s.handle];
                if (r.active && r.version == s.version) {
                    live.push_back(s);
                } else {
                    ++removed;
                }
            }
            kept += live.size();
            const bool shrank = live.size() < h.size();
            h.swap(live);
            if (shrank && !h.empty()) {
                for (std::size_t i = h.size() / 2; i-- > 0;) {
                    heap_sift_down(h, i);
                }
            }
        };
        filter_heap(underflow_);
        for (std::size_t idx = cur_bucket_; idx < buckets_.size(); ++idx) {
            filter_heap(buckets_[idx]);
        }
        for (std::size_t idx = 0; idx < cur_bucket_; ++idx) {
            if (!buckets_[idx].empty()) {
                removed += buckets_[idx].size();
                buckets_[idx].clear();
            }
        }
        filter_heap(overflow_);
        slot_count_ = kept;
        stale_skips += removed;
        ++resizes;
    }

    std::vector<Slot>* next_heap() {
        clean_heap(underflow_);
        if (!underflow_.empty()) {
            return &underflow_;
        }
        while (true) {
            while (cur_bucket_ < buckets_.size()) {
                clean_heap(buckets_[cur_bucket_]);
                if (!buckets_[cur_bucket_].empty()) {
                    if (maybe_rebalance_dense_bucket(cur_bucket_)) {
                        continue;
                    }
                    return &buckets_[cur_bucket_];
                }
                ++cur_bucket_;
            }
            clean_heap(overflow_);
            if (overflow_.empty()) {
                return nullptr;
            }
            if (rebalance_overflow()) {
                continue;
            }
            clean_heap(overflow_);
            return overflow_.empty() ? nullptr : &overflow_;
        }
    }
};

enum class Workload { Hold, Uniform, Qss };

template <typename Calendar>
std::vector<EventKey> run_workload(const std::string& name, std::size_t n_events,
                                   Workload wl, std::uint64_t seed,
                                   BenchStats& stats) {
    Calendar cal;
    cal.reserve(n_events * 2);
    std::mt19937_64 rng(seed);
    std::exponential_distribution<double> exp_dist(1.0);
    std::uniform_real_distribution<double> uni_dist(0.0, 200.0);
    std::uniform_int_distribution<int> prio_dist(-2, 2);

    std::vector<typename Calendar::Handle> handles;
    handles.reserve(n_events * 2);
    std::vector<EventKey> popped;
    popped.reserve(n_events * 2);

    double now = 0.0;
    std::uint64_t next_id = 0;
    std::uint64_t op_count = 0;

    const auto t0 = std::chrono::steady_clock::now();

    // Seed initial queue
    const std::size_t init_n = std::max<std::size_t>(64, n_events / 4);
    for (std::size_t i = 0; i < init_n; ++i) {
        double dt = 0.0;
        if (wl == Workload::Hold) {
            dt = exp_dist(rng);
        } else if (wl == Workload::Uniform) {
            dt = uni_dist(rng);
        } else {
            dt = (i % 7 == 0) ? 0.0 : (0.05 + 0.01 * static_cast<double>(i % 20));
        }
        handles.push_back(cal.push(now + dt, prio_dist(rng), next_id++));
        ++op_count;
    }

    // Hold / mixed update loop
    for (std::size_t step = 0; step < n_events; ++step) {
        EventKey k{};
        if (cal.pop(k)) {
            now = k.time;
            popped.push_back(k);
            ++op_count;
        }
        double dt = 0.0;
        if (wl == Workload::Hold) {
            dt = exp_dist(rng);
        } else if (wl == Workload::Uniform) {
            dt = uni_dist(rng);
        } else {
            dt = (step % 5 == 0) ? 0.0 : (0.02 + 0.03 * static_cast<double>(step % 16));
        }
        handles.push_back(cal.push(now + dt, prio_dist(rng), next_id++));
        ++op_count;

        if (wl == Workload::Qss && !handles.empty() && (step % 3 == 0)) {
            const std::size_t idx = static_cast<std::size_t>(rng() % handles.size());
            if (step % 6 == 0) {
                if (cal.cancel(handles[idx])) {
                    ++op_count;
                }
            } else {
                // Attempt reschedule if still active is tracked via deterministic try;
                // only reschedule the just-pushed handle so every calendar runs identical ops.
                cal.reschedule(handles.back(), now + dt * 0.5 + 0.01, prio_dist(rng));
                ++op_count;
            }
        }
    }

    EventKey rem{};
    while (cal.pop(rem)) {
        popped.push_back(rem);
        ++op_count;
    }

    const auto t1 = std::chrono::steady_clock::now();
    const double wall_s = std::chrono::duration<double>(t1 - t0).count();

    stats.name = name;
    stats.ops = op_count;
    stats.wall_s = wall_s;
    stats.ops_per_s = wall_s > 0.0 ? static_cast<double>(op_count) / wall_s : 0.0;
    stats.comparisons = cal.comparisons;
    stats.cancels = cal.cancels;
    stats.reschedules = cal.reschedules;
    stats.resizes = cal.resizes;
    stats.stale_skips = cal.stale_skips;
    stats.approx_bytes = cal.approx_bytes();
    stats.rss_kb = read_rss_kb();
    return popped;
}

void print_stats(const BenchStats& s) {
    std::cout << std::setprecision(10)
              << "calendar=" << s.name
              << " ops=" << s.ops
              << " wall_s=" << s.wall_s
              << " ops_per_s=" << s.ops_per_s
              << " comparisons=" << s.comparisons
              << " cancels=" << s.cancels
              << " reschedules=" << s.reschedules
              << " resizes=" << s.resizes
              << " stale_skips=" << s.stale_skips
              << " bytes=" << s.approx_bytes
              << " rss_kb=" << s.rss_kb << '\n';
}

void run_self_check(std::size_t n_events) {
    for (Workload wl : {Workload::Hold, Workload::Uniform, Workload::Qss}) {
        BenchStats s_bin, s_idx, s_d4, s_cq, s_bk;
        const auto ref = run_workload<BinaryHeapCalendar>("BinaryHeap", n_events, wl, 12345, s_bin);
        const auto v_idx = run_workload<IndexedHeapCalendar>("IndexedHeap", n_events, wl, 12345, s_idx);
        const auto v_d4 = run_workload<DaryHeapCalendar>("DaryHeap4", n_events, wl, 12345, s_d4);
        const auto v_cq = run_workload<CalendarQueue>("CalendarQueue", n_events, wl, 12345, s_cq);
        const auto v_bk = run_workload<BucketCalendar>("BucketCalendar", n_events, wl, 12345, s_bk);

        auto verify = [&](const std::string& label, const std::vector<EventKey>& got) {
            if (got.size() != ref.size()) {
                throw std::runtime_error(label + " popped count mismatch");
            }
            for (std::size_t i = 0; i < ref.size(); ++i) {
                if (!(got[i] == ref[i])) {
                    throw std::runtime_error(label + " trace diverged at index " + std::to_string(i));
                }
            }
        };
        verify("IndexedHeap", v_idx);
        verify("DaryHeap4", v_d4);
        verify("CalendarQueue", v_cq);
        verify("BucketCalendar", v_bk);
        if (wl == Workload::Qss) {
            print_stats(s_bin);
            print_stats(s_idx);
            print_stats(s_d4);
            print_stats(s_cq);
            print_stats(s_bk);
        }
    }
    std::cout << "calendar_bench_self_check=PASS events=" << n_events << '\n';
}

}  // namespace

int main(int argc, char** argv) {
    try {
        Workload wl = Workload::Hold;
        std::size_t n_events = 20000;
        bool self_check = false;

        for (int i = 1; i < argc; ++i) {
            const std::string arg(argv[i]);
            if (arg == "--self-check") {
                self_check = true;
            } else if (arg == "--workload" && i + 1 < argc) {
                const std::string val(argv[++i]);
                if (val == "hold") {
                    wl = Workload::Hold;
                } else if (val == "uniform") {
                    wl = Workload::Uniform;
                } else if (val == "qss") {
                    wl = Workload::Qss;
                } else {
                    throw std::runtime_error("workload must be hold|uniform|qss");
                }
            } else if (arg == "--events" && i + 1 < argc) {
                n_events = static_cast<std::size_t>(std::stoull(argv[++i]));
            } else {
                throw std::runtime_error("unknown option: " + arg);
            }
        }

        if (n_events < 10) {
            throw std::runtime_error("events must be >= 10");
        }

        if (self_check) {
            run_self_check(n_events);
            return 0;
        }

        BenchStats s_bin, s_idx, s_d4, s_cq, s_bk;
        run_workload<BinaryHeapCalendar>("BinaryHeap", n_events, wl, 42, s_bin);
        run_workload<IndexedHeapCalendar>("IndexedHeap", n_events, wl, 42, s_idx);
        run_workload<DaryHeapCalendar>("DaryHeap4", n_events, wl, 42, s_d4);
        run_workload<CalendarQueue>("CalendarQueue", n_events, wl, 42, s_cq);
        run_workload<BucketCalendar>("BucketCalendar", n_events, wl, 42, s_bk);
        print_stats(s_bin);
        print_stats(s_idx);
        print_stats(s_d4);
        print_stats(s_cq);
        print_stats(s_bk);
        return 0;
    } catch (const std::exception& exc) {
        std::cerr << "calendar_bench error: " << exc.what() << '\n';
        return 1;
    }
}
