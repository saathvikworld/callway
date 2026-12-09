import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class RouteChangeAlertScreen extends StatelessWidget {
  const RouteChangeAlertScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final alert = state.latestRouteAlert;

    return Scaffold(
      appBar: AppBar(title: const Text('Route-Change Alert')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: alert == null
                ? const Text('No route deviation detected. Your usual commute corridor is clear.')
                : Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text('ROUTE CHANGED',
                          style: TextStyle(color: AppTheme.dangerRed, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 8),
                      Text(alert.headline, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 10),
                      Text(alert.spokenMessage),
                      const SizedBox(height: 16),
                      ElevatedButton(
                        onPressed: () => state.voice.speakReminder(alert.spokenMessage),
                        child: const Text('Replay Voice Alert'),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () => state.acknowledgeAlert(alert.reminderId, 'acknowledged', false),
                        child: const Text('Acknowledge Safely'),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}
