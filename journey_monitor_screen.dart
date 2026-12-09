import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class JourneyMonitorScreen extends StatelessWidget {
  const JourneyMonitorScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();

    return Scaffold(
      appBar: AppBar(title: const Text('GPS Journey Monitor')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      state.isTrackingGps ? 'Live GPS Tracking Active' : 'GPS Standby',
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: AppTheme.cyanAccent),
                    ),
                    const SizedBox(height: 8),
                    Text('Route Deviation: ${state.lastDeviationM?.toStringAsFixed(1) ?? '--'} m'),
                    Text('Off-Route Streak: ${state.offRouteStreak}'),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.cyanAccent,
                foregroundColor: AppTheme.deepNavy,
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              icon: Icon(state.isTrackingGps ? Icons.stop : Icons.play_arrow),
              label: Text(state.isTrackingGps ? 'Stop Live GPS' : 'Start Live Background GPS'),
              onPressed: () async {
                if (state.isTrackingGps) {
                  state.stopLiveTracking();
                } else {
                  await state.startLiveTracking();
                }
              },
            ),
            if (state.activeAlert != null) ...[
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: () => Navigator.pushNamed(context, '/ai-call'),
                child: Text('Open Active Alert: ${state.activeAlert!.headline}'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
