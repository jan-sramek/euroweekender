using Microsoft.EntityFrameworkCore;
using WeekendFlights.Application.Interfaces;
using WeekendFlights.Application.Models;
using WeekendFlights.Application.Services;
using WeekendFlights.Domain.Entities;

namespace WeekendFlights.Infrastructure.Persistence.Repositories;

public class FlightRepository(
    WeekendFlightsDbContext db,
    IDbContextFactory<WeekendFlightsDbContext> dbContextFactory) : IFlightRepository
{
    public async Task UpsertFlightsAsync(List<Flight> flights)
    {
        if (flights == null || flights.Count == 0)
            return;
        
        flights = flights
            .GroupBy(f => f.KiwiId)
            .Select(g => g.First())
            .ToList();

        // Get existing flights by KiwiId
        var existingKiwiIds = flights.Select(f => f.KiwiId).ToList();
        var existingFlights = await db.Flights
            .Where(f => existingKiwiIds.Contains(f.KiwiId))
            .ToDictionaryAsync(f => f.KiwiId, f => f);
        
        

        foreach (var flight in flights)
        {
            if (existingFlights.TryGetValue(flight.KiwiId, out var existingFlight))
            {
                // Update existing flight
                var changed = UpdateFlightProperties(existingFlight, flight);
                if (changed)
                {
                    db.Flights.Update(existingFlight);
                }
            }
            else
            {
                // Add new flight
                await db.Flights.AddAsync(flight);
            }
        }

        await db.SaveChangesAsync();
    }

    public async Task<int> DeleteOldFlightsAsync(DateTime cutoffUtc, CancellationToken cancellationToken = default)
    {
        return await db.Flights
            .Where(f => f.UtcDeparture < cutoffUtc)
            .ExecuteDeleteAsync(cancellationToken);
    }

    public Task<Flight?> GetByIdAsync(int id, CancellationToken cancellationToken = default) =>
        db.Flights.AsNoTracking().FirstOrDefaultAsync(f => f.Id == id, cancellationToken);

    public async Task UpdateDeepLinkAsync(int id, string deepLink, CancellationToken cancellationToken = default)
    {
        await db.Flights
            .Where(f => f.Id == id)
            .ExecuteUpdateAsync(
                setters => setters.SetProperty(f => f.DeepLink, deepLink),
                cancellationToken);
    }

    public async Task<(IReadOnlyList<FlightListItem> Flights, int TotalCount)> GetFlightsAsync(
        string? cityCodeFrom,
        string? cityCodeTo,
        DateTime? departFromUtc,
        DateTime? departToUtc,
        int skip,
        int take,
        bool includeTotal = true,
        int? nightsInDest = null,
        double? priceFrom = null,
        double? priceTo = null,
        CancellationToken cancellationToken = default)
    {
        take = Math.Clamp(take, 1, 1000);
        skip = Math.Max(0, skip);

        var cityCodes = ParseCityCodes(cityCodeFrom);
        var hasPriceFilter = priceFrom.HasValue || priceTo.HasValue;
        if (cityCodes.Length > 1 && skip == 0)
        {
            return await GetFlightsPerCityAsync(
                cityCodes, cityCodeTo, departFromUtc, departToUtc, take, nightsInDest,
                priceFrom, priceTo, cancellationToken);
        }

        var query = BuildFlightSearchQuery(cityCodes, cityCodeTo, departFromUtc, departToUtc, nightsInDest);
        query = ApplyPriceFilter(query, priceFrom, priceTo);

        var totalCount = includeTotal
            ? await query.CountAsync(cancellationToken)
            : 0;

        if (skip == 0 && !hasPriceFilter)
        {
            var covered = await LoadCheapCoverageAsync(query, take, cancellationToken);
            return (covered, totalCount);
        }

        var flights = await ProjectOrdered(query)
            .Skip(skip)
            .Take(take)
            .ToListAsync(cancellationToken);

        return (flights, totalCount);
    }

    private const int PerCityFlightLimit = 200;
    private const int MaxMultiCityFlights = 1600;
    private const int CheapBandTake = 200;

    private async Task<(IReadOnlyList<FlightListItem> Flights, int TotalCount)> GetFlightsPerCityAsync(
        string[] cityCodes,
        string? cityCodeTo,
        DateTime? departFromUtc,
        DateTime? departToUtc,
        int take,
        int? nightsInDest,
        double? priceFrom,
        double? priceTo,
        CancellationToken cancellationToken)
    {
        var cityTasks = cityCodes.Select(code => LoadCityFlightsAsync(
            code, cityCodeTo, departFromUtc, departToUtc, nightsInDest, priceFrom, priceTo, cancellationToken));

        var cityResults = await Task.WhenAll(cityTasks);
        var byId = new Dictionary<int, FlightListItem>();

        foreach (var cityFlights in cityResults)
        {
            foreach (var flight in cityFlights)
                byId.TryAdd(flight.Id, flight);
        }

        var merged = KeepCheapCoverage(
            byId.Values,
            Math.Min(MaxMultiCityFlights, Math.Max(take, PerCityFlightLimit * cityCodes.Length)));

        return (merged, 0);
    }

    private async Task<List<FlightListItem>> LoadCityFlightsAsync(
        string cityCode,
        string? cityCodeTo,
        DateTime? departFromUtc,
        DateTime? departToUtc,
        int? nightsInDest,
        double? priceFrom,
        double? priceTo,
        CancellationToken cancellationToken)
    {
        await using var context = await dbContextFactory.CreateDbContextAsync(cancellationToken);
        var query = BuildFlightSearchQuery(context, [cityCode], cityCodeTo, departFromUtc, departToUtc, nightsInDest);
        query = ApplyPriceFilter(query, priceFrom, priceTo);

        if (priceFrom.HasValue || priceTo.HasValue)
        {
            return await ProjectOrdered(query)
                .Take(PerCityFlightLimit)
                .ToListAsync(cancellationToken);
        }

        return await LoadCheapCoverageAsync(query, PerCityFlightLimit, cancellationToken);
    }

    private async Task<List<FlightListItem>> LoadCheapCoverageAsync(
        IQueryable<Flight> query,
        int take,
        CancellationToken cancellationToken)
    {
        var cheapest = await ProjectOrdered(query)
            .Take(take)
            .ToListAsync(cancellationToken);

        var maxPrice = cheapest.Count == 0 ? 0 : cheapest.Max(DisplayPrice);
        if (!CheapFlightCoverage.NeedsHigherBands(cheapest.Count, take, (decimal)maxPrice))
            return cheapest;

        var mid = await ProjectOrdered(ApplyPriceFilter(
                query,
                (double)CheapFlightCoverage.LowBandEur,
                (double)CheapFlightCoverage.MidBandEur))
            .Take(CheapBandTake)
            .ToListAsync(cancellationToken);

        var high = await ProjectOrdered(ApplyPriceFilter(
                query,
                (double)CheapFlightCoverage.MidBandEur,
                (double)CheapFlightCoverage.TargetEur))
            .Take(CheapBandTake)
            .ToListAsync(cancellationToken);

        return MergeById(cheapest, mid, high);
    }

    private static IQueryable<Flight> ApplyPriceFilter(IQueryable<Flight> query, double? priceFrom, double? priceTo)
    {
        if (priceFrom is double from)
            query = query.Where(f => (f.FareAdults > 0 ? (double)f.FareAdults : f.Price) >= from);

        if (priceTo is double to)
            query = query.Where(f => (f.FareAdults > 0 ? (double)f.FareAdults : f.Price) <= to);

        return query;
    }

    private static IQueryable<FlightListItem> ProjectOrdered(IQueryable<Flight> query) =>
        ProjectSearchResults(query)
            .OrderBy(f => f.FareAdults > 0 ? (double)f.FareAdults : f.Price)
            .ThenBy(f => f.UtcDeparture);

    private static double DisplayPrice(FlightListItem flight) =>
        flight.FareAdults > 0 ? (double)flight.FareAdults : flight.Price;

    private static List<FlightListItem> MergeById(params IEnumerable<FlightListItem>[] pages)
    {
        var byId = new Dictionary<int, FlightListItem>();
        foreach (var page in pages)
        {
            foreach (var flight in page)
                byId.TryAdd(flight.Id, flight);
        }

        return byId.Values
            .OrderBy(DisplayPrice)
            .ThenBy(f => f.UtcDeparture)
            .ToList();
    }

    private static List<FlightListItem> KeepCheapCoverage(IEnumerable<FlightListItem> flights, int maxKeep)
    {
        var sorted = flights.OrderBy(DisplayPrice).ThenBy(f => f.UtcDeparture).ToList();
        var kept = new Dictionary<int, FlightListItem>();

        TakeBand(sorted, kept, 0, (double)CheapFlightCoverage.LowBandEur, CheapBandTake);
        TakeBand(sorted, kept, (double)CheapFlightCoverage.LowBandEur, (double)CheapFlightCoverage.MidBandEur, CheapBandTake);
        TakeBand(sorted, kept, (double)CheapFlightCoverage.MidBandEur, (double)CheapFlightCoverage.TargetEur, CheapBandTake);

        foreach (var flight in sorted)
        {
            if (kept.Count >= maxKeep)
                break;
            kept.TryAdd(flight.Id, flight);
        }

        return kept.Values
            .OrderBy(DisplayPrice)
            .ThenBy(f => f.UtcDeparture)
            .Take(maxKeep)
            .ToList();
    }

    private static void TakeBand(
        List<FlightListItem> sorted,
        Dictionary<int, FlightListItem> kept,
        double fromExclusive,
        double toInclusive,
        int limit)
    {
        var taken = 0;
        foreach (var flight in sorted)
        {
            if (taken >= limit)
                break;

            var price = DisplayPrice(flight);
            if (price <= fromExclusive || price > toInclusive)
                continue;

            if (kept.TryAdd(flight.Id, flight))
                taken++;
        }
    }

    private static IQueryable<FlightListItem> ProjectSearchResults(IQueryable<Flight> query) =>
        query.Select(f => new FlightListItem
        {
            Id = f.Id,
            DeepLink = f.DeepLink,
            FareAdults = f.FareAdults,
            NightsInDest = f.NightsInDest,
            Price = f.Price,
            TechnicalStops = f.TechnicalStops,
            TechnicalStopsReturn = f.TechnicalStopsReturn,
            DurationDeparture = f.DurationDeparture,
            DurationReturn = f.DurationReturn,
            FlyTo = f.FlyTo,
            FlyFrom = f.FlyFrom,
            CityFrom = f.CityFrom,
            CityTo = f.CityTo,
            CityCodeFrom = f.CityCodeFrom,
            CityCodeTo = f.CityCodeTo,
            CountryFrom = f.CountryFrom,
            CountryTo = f.CountryTo,
            LocalArrival = f.LocalArrival,
            LocalDeparture = f.LocalDeparture,
            LocalReturnDeparture = f.LocalReturnDeparture,
            LocalReturnArrival = f.LocalReturnArrival,
            AvailabilitySeats = f.AvailabilitySeats,
            UtcDeparture = f.UtcDeparture
        });

    private IQueryable<Flight> BuildFlightSearchQuery(
        string[] cityCodes,
        string? cityCodeTo,
        DateTime? departFromUtc,
        DateTime? departToUtc,
        int? nightsInDest = null) =>
        BuildFlightSearchQuery(db, cityCodes, cityCodeTo, departFromUtc, departToUtc, nightsInDest);

    private static IQueryable<Flight> BuildFlightSearchQuery(
        WeekendFlightsDbContext context,
        string[] cityCodes,
        string? cityCodeTo,
        DateTime? departFromUtc,
        DateTime? departToUtc,
        int? nightsInDest = null)
    {
        var query = context.Flights
            .AsNoTracking()
            .Where(f => f.UtcDeparture >= DateTime.UtcNow);

        if (cityCodes.Length > 0)
            query = WhereCityCodeFromIn(query, cityCodes);

        if (!string.IsNullOrWhiteSpace(cityCodeTo))
            query = query.Where(f => f.CityCodeTo == cityCodeTo);

        if (departFromUtc.HasValue)
            query = query.Where(f => f.UtcDeparture >= departFromUtc.Value);

        if (departToUtc.HasValue)
            query = query.Where(f => f.UtcDeparture <= departToUtc.Value);

        if (nightsInDest.HasValue)
            query = query.Where(f => f.NightsInDest == nightsInDest.Value);

        return query;
    }

    private static string[] ParseCityCodes(string? cityCodeFrom)
    {
        if (string.IsNullOrWhiteSpace(cityCodeFrom))
            return [];

        return cityCodeFrom
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Select(c => c.ToUpperInvariant())
            .Distinct()
            .ToArray();
    }

    public async Task<IReadOnlyList<OriginHubStats>> GetOriginHubStatsAsync(
        DateTime departFromUtc,
        DateTime departToUtc,
        CancellationToken cancellationToken = default)
    {
        // Split destination variety into a separate aggregate — nested Distinct().Count()
        // inside GroupBy has been unreliable across EF Core / Npgsql versions.
        var baseStats = await db.Flights
            .AsNoTracking()
            .Where(f => f.UtcDeparture >= departFromUtc && f.UtcDeparture <= departToUtc)
            .GroupBy(f => f.CityCodeFrom)
            .Select(g => new
            {
                CityCode = g.Key,
                OfferCount = g.Count(),
                MinPrice = g.Min(f => f.Price),
                AverageQuality = g.Average(f => f.Quality)
            })
            .ToListAsync(cancellationToken);

        var destinationCounts = await db.Flights
            .AsNoTracking()
            .Where(f => f.UtcDeparture >= departFromUtc && f.UtcDeparture <= departToUtc)
            .Select(f => new { f.CityCodeFrom, f.CityCodeTo })
            .Distinct()
            .GroupBy(x => x.CityCodeFrom)
            .Select(g => new { CityCode = g.Key, DestinationCount = g.Count() })
            .ToDictionaryAsync(x => x.CityCode, x => x.DestinationCount, StringComparer.OrdinalIgnoreCase, cancellationToken);

        return baseStats
            .Select(s => new OriginHubStats
            {
                CityCode = s.CityCode,
                OfferCount = s.OfferCount,
                MinPrice = s.MinPrice,
                AverageQuality = s.AverageQuality,
                DestinationCount = destinationCounts.GetValueOrDefault(s.CityCode)
            })
            .OrderByDescending(s => s.OfferCount)
            .ToList();
    }

    public async Task<IReadOnlyList<OriginDestinationStats>> GetTopDestinationsFromOriginAsync(
        string cityCodeFrom,
        DateTime departFromUtc,
        DateTime departToUtc,
        int limit,
        CancellationToken cancellationToken = default)
    {
        var origin = cityCodeFrom.Trim().ToUpperInvariant();
        if (origin.Length == 0 || limit <= 0)
            return Array.Empty<OriginDestinationStats>();

        var cheapMax = DestinationCheapRank.MaxPriceEur;
        return await db.Flights
            .AsNoTracking()
            .Where(f =>
                f.CityCodeFrom == origin &&
                f.UtcDeparture >= departFromUtc &&
                f.UtcDeparture <= departToUtc)
            .GroupBy(f => f.CityCodeTo)
            .Select(g => new OriginDestinationStats
            {
                CityCodeFrom = origin,
                CityCodeTo = g.Key,
                OfferCount = g.Count(),
                CheapOfferCount = g.Count(f => f.Price > 0 && f.Price <= cheapMax),
                MinPrice = g.Min(f => f.Price)
            })
            .OrderByDescending(s => s.CheapOfferCount)
            .ThenBy(s => s.MinPrice)
            .ThenByDescending(s => s.OfferCount)
            .Take(limit)
            .ToListAsync(cancellationToken);
    }

    public async Task<IReadOnlyList<OriginDestinationStats>> GetTopOriginsIntoDestinationAsync(
        string cityCodeTo,
        DateTime departFromUtc,
        DateTime departToUtc,
        int limit,
        CancellationToken cancellationToken = default)
    {
        var destination = cityCodeTo.Trim().ToUpperInvariant();
        if (destination.Length == 0 || limit <= 0)
            return Array.Empty<OriginDestinationStats>();

        var cheapMax = DestinationCheapRank.MaxPriceEur;
        return await db.Flights
            .AsNoTracking()
            .Where(f =>
                f.CityCodeTo == destination &&
                f.UtcDeparture >= departFromUtc &&
                f.UtcDeparture <= departToUtc)
            .GroupBy(f => f.CityCodeFrom)
            .Select(g => new OriginDestinationStats
            {
                CityCodeFrom = g.Key,
                CityCodeTo = destination,
                OfferCount = g.Count(),
                CheapOfferCount = g.Count(f => f.Price > 0 && f.Price <= cheapMax),
                MinPrice = g.Min(f => f.Price)
            })
            .OrderByDescending(s => s.CheapOfferCount)
            .ThenBy(s => s.MinPrice)
            .ThenByDescending(s => s.OfferCount)
            .Take(limit)
            .ToListAsync(cancellationToken);
    }

    public async Task<IReadOnlyList<string>> GetOriginCityCodesMissingReturnTimesAsync(
        CancellationToken cancellationToken = default)
    {
        return await db.Flights
            .AsNoTracking()
            .Where(f => f.UtcDeparture >= DateTime.UtcNow && f.LocalReturnDeparture == null)
            .Select(f => f.CityCodeFrom)
            .Distinct()
            .OrderBy(code => code)
            .ToListAsync(cancellationToken);
    }

    private static IQueryable<Flight> WhereCityCodeFromIn(IQueryable<Flight> query, string[] codes)
    {
        if (codes.Length == 0)
            return query;

        if (codes.Length == 1)
            return query.Where(f => f.CityCodeFrom == codes[0]);

        // EF Core can mistranslate array.Contains(column) for PostgreSQL; build explicit OR instead.
        var parameter = System.Linq.Expressions.Expression.Parameter(typeof(Flight), "f");
        var cityCodeFrom = System.Linq.Expressions.Expression.Property(parameter, nameof(Flight.CityCodeFrom));

        System.Linq.Expressions.Expression? orExpression = null;
        foreach (var code in codes)
        {
            var equals = System.Linq.Expressions.Expression.Equal(
                cityCodeFrom,
                System.Linq.Expressions.Expression.Constant(code));
            orExpression = orExpression == null
                ? equals
                : System.Linq.Expressions.Expression.OrElse(orExpression, equals);
        }

        var lambda = System.Linq.Expressions.Expression.Lambda<Func<Flight, bool>>(orExpression!, parameter);
        return query.Where(lambda);
    }

    private static bool UpdateFlightProperties(Flight existing, Flight updated)
    {
        var changed = false;

        changed |= SetIfChanged(existing.CountryFrom, updated.CountryFrom, v => existing.CountryFrom = v);
        changed |= SetIfChanged(existing.CountryTo, updated.CountryTo, v => existing.CountryTo = v);
        changed |= SetIfChanged(existing.DeepLink, updated.DeepLink, v => existing.DeepLink = v);
        changed |= SetIfChanged(existing.Distance, updated.Distance, v => existing.Distance = v);
        changed |= SetIfChanged(existing.DurationDeparture, updated.DurationDeparture, v => existing.DurationDeparture = v);
        changed |= SetIfChanged(existing.DurationReturn, updated.DurationReturn, v => existing.DurationReturn = v);
        changed |= SetIfChanged(existing.DurationTotal, updated.DurationTotal, v => existing.DurationTotal = v);
        changed |= SetIfChanged(existing.FacilitatedBookingAvailable, updated.FacilitatedBookingAvailable, v => existing.FacilitatedBookingAvailable = v);
        changed |= SetIfChanged(existing.FareAdults, updated.FareAdults, v => existing.FareAdults = v);
        changed |= SetIfChanged(existing.FareChildern, updated.FareChildern, v => existing.FareChildern = v);
        changed |= SetIfChanged(existing.FareInfants, updated.FareInfants, v => existing.FareInfants = v);
        changed |= SetIfChanged(existing.HasAirportChange, updated.HasAirportChange, v => existing.HasAirportChange = v);
        changed |= SetIfChanged(existing.LocalArrival, updated.LocalArrival, v => existing.LocalArrival = v);
        changed |= SetIfChanged(existing.LocalDeparture, updated.LocalDeparture, v => existing.LocalDeparture = v);
        changed |= SetIfChanged(existing.LocalReturnDeparture, updated.LocalReturnDeparture, v => existing.LocalReturnDeparture = v);
        changed |= SetIfChanged(existing.LocalReturnArrival, updated.LocalReturnArrival, v => existing.LocalReturnArrival = v);
        changed |= SetIfChanged(existing.NightsInDest, updated.NightsInDest, v => existing.NightsInDest = v);
        changed |= SetIfChanged(existing.PnrCount, updated.PnrCount, v => existing.PnrCount = v);
        changed |= SetIfChanged(existing.Price, updated.Price, v => existing.Price = v);
        changed |= SetIfChanged(existing.Quality, updated.Quality, v => existing.Quality = v);
        changed |= SetIfChanged(existing.TechnicalStops, updated.TechnicalStops, v => existing.TechnicalStops = v);
        changed |= SetIfChanged(existing.TechnicalStopsReturn, updated.TechnicalStopsReturn, v => existing.TechnicalStopsReturn = v);
        changed |= SetIfChanged(existing.ThrowAwayTicketing, updated.ThrowAwayTicketing, v => existing.ThrowAwayTicketing = v);
        changed |= SetIfChanged(existing.HiddenCityTicketing, updated.HiddenCityTicketing, v => existing.HiddenCityTicketing = v);
        changed |= SetIfChanged(existing.AvailabilitySeats, updated.AvailabilitySeats, v => existing.AvailabilitySeats = v);
        changed |= SetIfChanged(existing.VirtualInterlining, updated.VirtualInterlining, v => existing.VirtualInterlining = v);
        changed |= SetIfChanged(existing.FlyTo, updated.FlyTo, v => existing.FlyTo = v);
        changed |= SetIfChanged(existing.FlyFrom, updated.FlyFrom, v => existing.FlyFrom = v);
        changed |= SetIfChanged(existing.CityFrom, updated.CityFrom, v => existing.CityFrom = v);
        changed |= SetIfChanged(existing.CityTo, updated.CityTo, v => existing.CityTo = v);
        changed |= SetIfChanged(existing.CityCodeFrom, updated.CityCodeFrom, v => existing.CityCodeFrom = v);
        changed |= SetIfChanged(existing.CityCodeTo, updated.CityCodeTo, v => existing.CityCodeTo = v);
        changed |= SetIfChanged(existing.UtcArrival, updated.UtcArrival, v => existing.UtcArrival = v);
        changed |= SetIfChanged(existing.UtcDeparture, updated.UtcDeparture, v => existing.UtcDeparture = v);

        return changed;
    }
    
    private static bool SetIfChanged<T>(T current, T updated, Action<T> setter)
    {
        if (!EqualityComparer<T>.Default.Equals(current, updated))
        {
            setter(updated);
            return true;
        }

        return false;
    }
}
