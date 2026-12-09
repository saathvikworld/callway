import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/models.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class StreetDiscoveryScreen extends StatefulWidget {
  const StreetDiscoveryScreen({super.key});

  @override
  State<StreetDiscoveryScreen> createState() => _StreetDiscoveryScreenState();
}

class _StreetDiscoveryScreenState extends State<StreetDiscoveryScreen> {
  StreetDiscoveryModel? _selectedStreet;
  final Set<String> _pickedItems = {};

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    _selectedStreet ??= state.activeStreetDiscovery ?? (state.streets.isNotEmpty ? state.streets.first : null);

    return Scaffold(
      appBar: AppBar(title: const Text('Famous Streets & Shops')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          if (_selectedStreet != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(_selectedStreet!.streetName,
                        style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 4),
                    Text('Famous for: ${_selectedStreet!.famousFor}',
                        style: const TextStyle(color: AppTheme.cyanAccent, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    Text('Buy from: ${_selectedStreet!.shopName} (${_selectedStreet!.shopAddress})'),
                    const SizedBox(height: 12),
                    const Text('Select Items to Buy:', style: TextStyle(fontWeight: FontWeight.bold)),
                    ..._selectedStreet!.recommendedItems.map(
                      (item) => CheckboxListTile(
                        title: Text(item.name),
                        subtitle: Text('${item.category} ${item.priceHint}'),
                        value: _pickedItems.contains(item.name),
                        onChanged: (checked) {
                          setState(() {
                            if (checked == true) {
                              _pickedItems.add(item.name);
                            } else {
                              _pickedItems.remove(item.name);
                            }
                          });
                        },
                      ),
                    ),
                    const SizedBox(height: 10),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.cyanAccent,
                        foregroundColor: AppTheme.deepNavy,
                      ),
                      onPressed: _pickedItems.isEmpty
                          ? null
                          : () async {
                              await state.buyStreetItems(
                                streetId: _selectedStreet!.streetId,
                                shopId: _selectedStreet!.shopId,
                                selectedItems: _pickedItems.toList(),
                                createTask: false,
                              );
                              if (!context.mounted) return;
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(content: Text('Purchased from ${_selectedStreet!.shopName}!')),
                              );
                            },
                      child: const Text('Buy Selected Items at Shop'),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 12),
          const Text('All Mapped Famous Streets', style: TextStyle(fontWeight: FontWeight.bold)),
          ...state.streets.map(
            (st) => Card(
              child: ListTile(
                title: Text(st.streetName),
                subtitle: Text('${st.famousFor}\nShop: ${st.shopName}'),
                isThreeLine: true,
                onTap: () => setState(() {
                  _selectedStreet = st;
                  _pickedItems.clear();
                }),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
