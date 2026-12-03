// Run with check-xray-pool.sh against the Xray module used by the project.
// Only the outbound inventory and observatory are fixtures. No listeners or probes start.
package pool_test

import (
	"context"
	"encoding/json"
	"os"
	"slices"
	"testing"

	"github.com/xtls/xray-core/app/observatory"
	"github.com/xtls/xray-core/core"
	"github.com/xtls/xray-core/features/extension"
	"github.com/xtls/xray-core/features/outbound"
	"github.com/xtls/xray-core/infra/conf"
	"google.golang.org/protobuf/proto"
)

type observations struct {
	result observatory.ObservationResult
}

func (*observations) Type() interface{} { return extension.ObservatoryType() }
func (*observations) Start() error      { return nil }
func (*observations) Close() error      { return nil }
func (o *observations) GetObservation(context.Context) (proto.Message, error) {
	return &o.result, nil
}

type poolOutbounds struct {
	outbound.Manager
	tags []string
}

func (p *poolOutbounds) Select(_ []string) []string { return p.tags }

func TestPoolStrategies(t *testing.T) {
	raw, err := os.ReadFile(os.Getenv("POOL_BALANCERS"))
	if err != nil {
		t.Fatal(err)
	}
	var rules map[string]conf.BalancingRule
	if err := json.Unmarshal(raw, &rules); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"leastPing", "leastLoad", "roundRobin", "random"} {
		t.Run(name, func(t *testing.T) {
			spec, ok := rules[name]
			if !ok || spec.Strategy.Type != name || spec.FallbackTag != "proxy" ||
				!slices.Equal(spec.Selectors, []string{"proxy"}) {
				t.Fatalf("incorrect pool configuration: %+v", spec)
			}
			observer, instance := &observations{}, &core.Instance{}
			if err := instance.AddFeature(observer); err != nil {
				t.Fatal(err)
			}
			ctx := context.WithValue(context.Background(), core.XrayKey(1), instance)
			manager := &poolOutbounds{tags: []string{"proxy", "proxy-2", "proxy-3"}}
			rule, err := spec.Build()
			if err != nil {
				t.Fatal(err)
			}
			balancer, err := rule.Build(manager, nil)
			if err != nil {
				t.Fatal(err)
			}
			balancer.InjectContext(ctx)
			pick := func(allowed ...string) {
				t.Helper()
				got, err := balancer.PickOutbound()
				if err != nil || !slices.Contains(allowed, got) {
					t.Fatalf("got %q, err=%v, allowed=%v", got, err, allowed)
				}
			}
			const measured = int64(1_800_000_000)
			first := &observatory.OutboundStatus{OutboundTag: "proxy", Alive: true, Delay: 20, LastTryTime: measured, LastSeenTime: measured}
			second := &observatory.OutboundStatus{OutboundTag: "proxy-2", Alive: true, Delay: 20, LastTryTime: measured, LastSeenTime: measured}
			third := &observatory.OutboundStatus{OutboundTag: "proxy-3", Alive: false, Delay: 1, LastTryTime: measured}
			observer.result.Status = []*observatory.OutboundStatus{second, first, third}
			// Equal readings: leastPing keeps the first matching observation. Round-robin
			// follows candidate order. Random and leastLoad may return either healthy peer.
			switch name {
			case "leastPing":
				pick("proxy-2")
			case "roundRobin":
				pick("proxy")
				pick("proxy-2")
				pick("proxy")
			default:
				for range 12 {
					pick("proxy", "proxy-2")
				}
			}
			// Different RTTs and a lossy measurement distinguish the two quality strategies.
			// With a nonzero tolerance, a consistently fast but lossy peer is excluded by leastLoad.
			if name == "leastPing" || name == "leastLoad" {
				first.Delay, second.Delay = 10, 50
				first.HealthPing = &observatory.HealthPingMeasurementResult{All: 10, Fail: 2}
				second.HealthPing = &observatory.HealthPingMeasurementResult{All: 10}
				if name == "leastPing" {
					pick("proxy")
				} else {
					pick("proxy-2")
				}
				first.HealthPing, second.HealthPing = nil, nil
			}
			// A single old positive observation remains eligible until the next probe
			// supplies a new result. The core does not impose a separate timestamp cutoff.
			first.Alive = false
			second.LastTryTime, second.LastSeenTime = 1, 1
			pick("proxy-2")
			second.Alive = false
			second.LastTryTime = measured
			pick("proxy") // all offline: use configured fallback and never direct
			third.Alive, third.LastSeenTime = true, measured
			pick("proxy-3")
			manager.tags = []string{"proxy", "proxy-2"} // subscriber removed the healthy member
			pick("proxy")
			first.Alive = true
			manager.tags = []string{"proxy", "proxy-2", "proxy-3"}
			third.Alive = false
			pick("proxy")
		})
	}
}
