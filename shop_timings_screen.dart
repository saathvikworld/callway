import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';

class ShopTimingsScreen extends StatefulWidget {
  const ShopTimingsScreen({super.key});

  @override
  State<ShopTimingsScreen> createState() => _ShopTimingsScreenState();
}

class _ShopTimingsScreenState extends State<ShopTimingsScreen> {
  String? _shopId;
  bool _timingsKnown = true;
  final _openCtrl = TextEditingController(text: '08:00');
  final _closeCtrl = TextEditingController(text: '19:00');
  bool _closedSunday = false;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    _shopId ??= state.shops.isNotEmpty ? state.shops.first.id : null;

    return Scaffold(
      appBar: AppBar(title: const Text('Shop Timings')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            DropdownButtonFormField<String>(
              value: _shopId,
              items: state.shops.map((s) => DropdownMenuItem(value: s.id, child: Text(s.name))).toList(),
              onChanged: (v) => setState(() => _shopId = v),
              decoration: const InputDecoration(labelText: 'Select Shop'),
            ),
            const SizedBox(height: 12),
            SwitchListTile(
              value: _timingsKnown,
              onChanged: (v) => setState(() => _timingsKnown = v),
              title: const Text('Timings Known / Confirmed'),
            ),
            TextField(controller: _openCtrl, decoration: const InputDecoration(labelText: 'Opening Time (HH:MM)')),
            const SizedBox(height: 12),
            TextField(controller: _closeCtrl, decoration: const InputDecoration(labelText: 'Closing Time (HH:MM)')),
            SwitchListTile(
              value: _closedSunday,
              onChanged: (v) => setState(() => _closedSunday = v),
              title: const Text('Closed on Sundays'),
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: _shopId == null
                  ? null
                  : () async {
                      final days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
                      final weekly = {
                        for (final d in days)
                          d: {
                            'open': _openCtrl.text.trim(),
                            'close': _closeCtrl.text.trim(),
                            'closed': d == 'sunday' ? _closedSunday : false,
                          }
                      };
                      await state.updateShopTimings(
                        _shopId!,
                        _timingsKnown,
                        weekly,
                        _closedSunday ? ['sunday'] : [],
                      );
                      if (mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Shop timings saved.')),
                        );
                      }
                    },
              child: const Text('Save Shop Schedule'),
            ),
          ],
        ),
      ),
    );
  }
}
