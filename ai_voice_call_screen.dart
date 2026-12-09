import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class AiVoiceCallScreen extends StatelessWidget {
  const AiVoiceCallScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final alert = state.activeAlert;

    return Scaffold(
      backgroundColor: AppTheme.deepNavy,
      appBar: AppBar(title: const Text('AI Voice Calling Agent')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Center(
          child: alert == null
              ? const Text('No active AI call right now.')
              : Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const CircleAvatar(
                      radius: 44,
                      backgroundColor: AppTheme.cyanAccent,
                      child: Icon(Icons.phone_in_talk, size: 42, color: AppTheme.deepNavy),
                    ),
                    const SizedBox(height: 16),
                    Text(alert.headline,
                        textAlign: TextAlign.center,
                        style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    Text(alert.shopName, style: const TextStyle(color: AppTheme.cyanAccent)),
                    const SizedBox(height: 18),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Text(alert.spokenMessage, style: const TextStyle(fontSize: 15, height: 1.5)),
                      ),
                    ),
                    const SizedBox(height: 22),
                    Row(
                      children: [
                        Expanded(
                          child: ElevatedButton(
                            onPressed: () => state.voice.speakReminder(alert.spokenMessage),
                            child: const Text('Speak Aloud'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: ElevatedButton(
                            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.successGreen),
                            onPressed: () async {
                              await state.acknowledgeAlert(alert.reminderId, 'completed_via_call', true);
                              if (context.mounted) Navigator.pushReplacementNamed(context, '/completion');
                            },
                            child: const Text('Mark Done'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    TextButton(
                      onPressed: () async {
                        await state.acknowledgeAlert(alert.reminderId, 'acknowledged', false);
                        if (context.mounted) Navigator.pop(context);
                      },
                      child: const Text('Safe Acknowledge (Dismiss)'),
                    ),
                  ],
                ),
        ),
      ),
    );
  }
}
